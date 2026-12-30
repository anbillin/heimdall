---
patron: abandonar-proceso-cancelar-no-sale
area: formulario-documentos
estado: confirmado
tickets: [BO-18265]
primera_vez: 2026-12-29
ultima_revision: 2026-12-30
version_analizada: gofre v1.292.0
---

# «Cancelar» en «Abandonar proceso» no lleva a Personalización

## Síntoma (como lo cuenta el usuario)

- Creando una factura pulsa «Ver configuración general» (antes, «Configurar más opciones»), sale «Abandonar proceso» y «Cancelar» no le lleva a Personalización.

## Señales para reconocerlo

- Negocio sin Verifactu y documento que no es presupuesto: en los demás no existe el botón.
- El formulario tenía algún campo tocado. Sin tocar, va directo y no hay modal.
- No deja logs: no hay llamada a la API.

## Causa

Reproducido con un test del hook. El modal recibe `onCancel: handleClose` (`gofre src/modules/Documents/components/TwoStepsForm/FirstStep/hooks/useDocumentSettingsConfirmModal.ts:24`). Ya era así en v1.290.2: no es una regresión de BO-17651. Detalle en [sistema/formulario-documentos.md](../sistema/formulario-documentos.md).

## Qué hacer

- Fix propuesto en gofre (`informes/BO-18265/prompt-implementacion.md`, fuera de git), sin aplicar.
- Decidido el 2026-12-30 por quien llevaba la investigación: al crear, «Cancelar» sale a Personalización, conserva su texto y omite el aviso de autoguardado. En edición, recurrente y prueba sigue significando quedarse.

## Historial

- 2026-12-30 · BO-18265 · diagnosticado y reproducido con test; fix probado en copia aislada.
