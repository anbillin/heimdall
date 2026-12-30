"""Pruebas de scripts/sync-repos.sh: qué base elige para repos/tortilla y repos/gofre.

Monta repos git temporales (origen y clon de tortilla, gofre y continuous-delivery) y
ejecuta el script contra ellos; no toca los repos reales ni la red.
"""
import os
import subprocess
import tempfile
import unittest
from pathlib import Path

SCRIPT = Path(__file__).resolve().parent.parent / "scripts" / "sync-repos.sh"

ENTORNO_GIT = {
    "GIT_AUTHOR_NAME": "prueba",
    "GIT_AUTHOR_EMAIL": "prueba@example.invalid",
    "GIT_COMMITTER_NAME": "prueba",
    "GIT_COMMITTER_EMAIL": "prueba@example.invalid",
    "GIT_CONFIG_GLOBAL": os.devnull,
    "GIT_CONFIG_SYSTEM": os.devnull,
}


def git(repo, *args):
    resultado = subprocess.run(
        ["git", "-C", str(repo), *args],
        env={**os.environ, **ENTORNO_GIT},
        capture_output=True,
        text=True,
        check=True,
    )
    return resultado.stdout.strip()


class SyncReposTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.raiz = Path(tmp.name)
        self.commits = {}

    def commit(self, origen, nombre):
        (origen / "fichero.txt").write_text(nombre)
        git(origen, "add", "-A")
        git(origen, "commit", "-q", "-m", nombre)
        self.commits[(origen.name, nombre)] = git(origen, "rev-parse", "--short", "HEAD")

    def producto(self, nombre, tags=(), hotfixes=()):
        """Origen con development, tags y ramas de hotfixes (cada una con un commit propio), y su clon."""
        origen = self.raiz / "origen" / nombre
        origen.mkdir(parents=True)
        git(origen, "init", "-q", "-b", "development")
        self.commit(origen, "inicial")
        git(origen, "branch", "feat/gofrera-mcp")
        for tag in tags:
            self.commit(origen, tag)
            git(origen, "tag", tag)
        self.commit(origen, "development")
        for rama in hotfixes:
            partida = "v" + rama.rpartition("batch-from-")[2].replace("-", ".")
            if partida not in tags:
                partida = tags[-1] if tags else "development"
            git(origen, "checkout", "-q", "-b", rama, partida)
            self.commit(origen, rama)
        git(origen, "checkout", "-q", "development")
        return self.clonar(origen)

    def continuous_delivery(self, tortilla, gofre):
        origen = self.raiz / "origen" / "continuous-delivery"
        for nombre, version in (("tortilla-pro", tortilla), ("gofre-pro", gofre)):
            helmfile = origen / "billin-pro" / nombre / "helmfile.yaml"
            helmfile.parent.mkdir(parents=True)
            helmfile.write_text(f"releases:\n  - name: {nombre}\n    version: {version}\n")
        git(origen, "init", "-q", "-b", "main")
        git(origen, "add", "-A")
        git(origen, "commit", "-q", "-m", "versiones")
        return self.clonar(origen)

    def clonar(self, origen):
        clon = self.raiz / "src" / origen.name
        clon.parent.mkdir(exist_ok=True)
        git(self.raiz, "clone", "-q", str(origen), str(clon))
        return clon

    def sincronizar(self, tortilla, gofre, cd):
        destino = self.raiz / "repos"
        resultado = subprocess.run(
            ["bash", str(SCRIPT), "--sin-npm"],
            env={
                **os.environ,
                **ENTORNO_GIT,
                "TORTILLA_SRC": str(tortilla),
                "GOFRE_SRC": str(gofre),
                "CD_SRC": str(cd),
                "HEIMDALL_REPOS": str(destino),
            },
            capture_output=True,
            text=True,
        )
        self.assertEqual(resultado.returncode, 0, resultado.stderr)
        bases = {}
        for linea in (destino / "BASE.txt").read_text().splitlines():
            if linea.startswith("#"):
                continue
            nombre, *campos = linea.split()
            bases[nombre] = dict(campo.split("=", 1) for campo in campos)
            bases[nombre]["HEAD"] = git(destino / nombre, "rev-parse", "--short", "HEAD")
        return bases, resultado

    def test_elige_la_rama_de_hotfixes_del_tag_desplegado(self):
        tortilla = self.producto("tortilla", tags=["v5.163.0", "v5.164.0"], hotfixes=["hotfix/batch-from-5-164-0"])
        gofre = self.producto(
            "gofre",
            tags=["v1.289.2", "v1.292.0"],
            hotfixes=["hotfix/batch-from-1-289-2", "hotfix/batch-from-1-292-0"],
        )
        bases, _ = self.sincronizar(tortilla, gofre, self.continuous_delivery("v5.164.0", "v1.292.0"))

        self.assertEqual(bases["tortilla"]["desplegado"], "v5.164.0")
        self.assertEqual(bases["tortilla"]["base"], "origin/hotfix/batch-from-5-164-0")
        self.assertEqual(bases["tortilla"]["HEAD"], self.commits[("tortilla", "hotfix/batch-from-5-164-0")])
        self.assertEqual(bases["tortilla"]["commit"], bases["tortilla"]["HEAD"])
        self.assertEqual(bases["gofre"]["base"], "origin/hotfix/batch-from-1-292-0")
        self.assertEqual(bases["gofre"]["HEAD"], self.commits[("gofre", "hotfix/batch-from-1-292-0")])

    def test_elige_la_rama_sobre_un_tag_posterior_al_desplegado(self):
        tortilla = self.producto("tortilla", tags=["v5.164.0"])
        gofre = self.producto(
            "gofre",
            tags=["v1.292.0", "v1.293.0"],
            hotfixes=["hotfix/batch-from-1-292-0", "hotfix/batch-from-1-293-0"],
        )
        bases, _ = self.sincronizar(tortilla, gofre, self.continuous_delivery("v5.164.0", "v1.292.0"))

        self.assertEqual(bases["gofre"]["base"], "origin/hotfix/batch-from-1-293-0")
        self.assertEqual(bases["gofre"]["HEAD"], self.commits[("gofre", "hotfix/batch-from-1-293-0")])

    def test_compara_versiones_como_numeros(self):
        tortilla = self.producto("tortilla", tags=["v5.164.0"])
        gofre = self.producto(
            "gofre",
            tags=["v1.9.0", "v1.10.0"],
            hotfixes=["hotfix/batch-from-1-9-0", "hotfix/batch-from-1-10-0"],
        )
        bases, _ = self.sincronizar(tortilla, gofre, self.continuous_delivery("v5.164.0", "v1.9.0"))

        self.assertEqual(bases["gofre"]["base"], "origin/hotfix/batch-from-1-10-0")

    def test_sin_rama_vigente_elige_el_tag_desplegado(self):
        tortilla = self.producto("tortilla", tags=["v5.164.0"])
        gofre = self.producto(
            "gofre",
            tags=["v1.289.2", "v1.292.0"],
            hotfixes=["hotfix/batch-from-1-289-2", "hotfix/otra-cosa"],
        )
        bases, _ = self.sincronizar(tortilla, gofre, self.continuous_delivery("v5.164.0", "v1.292.0"))

        self.assertEqual(bases["tortilla"]["base"], "v5.164.0")
        self.assertEqual(bases["tortilla"]["HEAD"], self.commits[("tortilla", "v5.164.0")])
        self.assertEqual(bases["gofre"]["base"], "v1.292.0")
        self.assertEqual(bases["gofre"]["HEAD"], self.commits[("gofre", "v1.292.0")])

    def test_sin_tag_ni_rama_elige_development_y_avisa(self):
        tortilla = self.producto("tortilla", tags=["v5.164.0"])
        gofre = self.producto("gofre", tags=["v1.289.2"])
        bases, resultado = self.sincronizar(tortilla, gofre, self.continuous_delivery("v5.164.0", "v1.292.0"))

        self.assertEqual(bases["gofre"]["base"], "origin/development")
        self.assertEqual(bases["gofre"]["HEAD"], self.commits[("gofre", "development")])
        self.assertIn("el tag v1.292.0 no existe en gofre", resultado.stderr)

    def test_al_resincronizar_mueve_el_worktree_a_la_rama_nueva(self):
        tortilla = self.producto("tortilla", tags=["v5.164.0"])
        gofre = self.producto("gofre", tags=["v1.292.0"])
        cd = self.continuous_delivery("v5.164.0", "v1.292.0")
        bases, _ = self.sincronizar(tortilla, gofre, cd)
        self.assertEqual(bases["gofre"]["base"], "v1.292.0")

        origen = self.raiz / "origen" / "gofre"
        git(origen, "checkout", "-q", "-b", "hotfix/batch-from-1-292-0", "v1.292.0")
        self.commit(origen, "hotfix/batch-from-1-292-0")
        bases, _ = self.sincronizar(tortilla, gofre, cd)

        self.assertEqual(bases["gofre"]["base"], "origin/hotfix/batch-from-1-292-0")
        self.assertEqual(bases["gofre"]["HEAD"], self.commits[("gofre", "hotfix/batch-from-1-292-0")])


if __name__ == "__main__":
    unittest.main()
