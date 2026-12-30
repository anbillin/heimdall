---
patron: recargo-no-llega-a-presupuestos-proformas
area: formulario-documentos
estado: confirmado
tickets: [BO-18252]
primera_vez: 2026-12-29
ultima_revision: 2026-12-30
version_analizada: gofre v1.292.0
---

# El recargo de equivalencia no llega (o se borra) en presupuestos y proformas

## Síntoma (como lo cuenta el usuario)

- El recargo de la primera factura no sale marcado en presupuestos o proformas, a menudo con el IRPF bien.
- En Verifactu: «lo activo en Personalización y se vuelve a quitar».

## Señales para reconocerlo

- Sin Verifactu: hay un presupuesto o proforma creado con IRPF, o editado, **antes** de la primera factura. Si solo falla la proforma, el presupuesto llevaba IRPF y recargo. Si falta también el IRPF, hubo edición.
- Verifactu: en logs, `PUT /default-values/{invoice,quote,proforma}-business` con `hasSalesEqualizationTax:false` justo antes de cada `POST /invoices`, no solo de la primera.
- Si se desmarca **al elegir cliente**, no es esto: lo pone la ficha del contacto.
- Si es un albarán, mira antes [albaran-no-hereda-valores-primera-factura](albaran-no-hereda-valores-primera-factura.md).

## Causa

Tres vías, reproducidas con test (rutas bajo `src/modules/Documents/`):

1. `hooks/usePreCreateDocument.ts:68`: una retención ya guardada bloquea también la copia del recargo.
2. `Update/hooks/useUpdateDocumentSubmit.ts:103`: editar un presupuesto marca la primera factura como ya creada.
3. `hooks/verifactu/useDocumentValidateVerifactu.ts:62-65`: validar guarda valores como si cada factura fuera la primera. Visto en producción (2026-12-29: 446 escrituras, 216 sesiones).

## Qué hacer

- Mientras tanto: marcarlo en Personalización; en Verifactu, revisarlo en cada documento.
- Fix propuesto en gofre (`informes/BO-18252/`, fuera de git), sin aplicar. Comparte bloque con el de BO-18253.

## Historial

- 2026-12-30 · BO-18252 · las tres vías reproducidas con test; fix probado en copia aislada, no en navegador. Sin confirmar cuál vio QA (negocio sin Verifactu: 1 o 2).
