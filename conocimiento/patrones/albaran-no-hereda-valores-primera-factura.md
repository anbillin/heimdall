---
patron: albaran-no-hereda-valores-primera-factura
area: formulario-documentos
estado: confirmado
tickets: [BO-18253]
primera_vez: 2026-12-29
ultima_revision: 2026-12-30
version_analizada: gofre v1.292.0
---

# El albarán no hereda recargo ni IRPF de la primera factura

## Síntoma (como lo cuenta el usuario)

- Emite la primera factura con recargo de equivalencia o IRPF y, al crear un albarán, salen sin marcar. En presupuestos y proformas sí salen.

## Señales para reconocerlo

- `default-values` del negocio: `invoice-business` con `retentionPercentage` o `hasSalesEqualizationTax`, y `delivery-note-business` sin ellos o inexistente (deducido del código, no visto en datos).
- El usuario no ha guardado Personalización después: eso sí rellena albaranes.
- Si solo se desmarca el recargo **al elegir cliente**, no es esto: lo pone la ficha del contacto.

## Causa

Reproducido con un test. `gofre src/modules/Documents/hooks/usePreCreateDocument.ts:68-98` copia los valores de la primera factura a presupuestos y proformas, y omite albaranes. Detalle en [sistema/formulario-documentos.md](../sistema/formulario-documentos.md).

## Qué hacer

- Mientras tanto: marcarlos a mano o guardar Personalización.
- Fix propuesto en gofre (`informes/BO-18253/prompt-implementacion.md`, fuera de git), sin aplicar. No es retroactivo.

## Historial

- 2026-12-30 · BO-18253 · diagnosticado y reproducido con test; fix probado en copia aislada, no en navegador.
