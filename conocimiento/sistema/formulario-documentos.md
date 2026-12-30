---
area: formulario-documentos
version_leida: gofre v1.292.0
ultima_revision: 2026-12-30
---

# Formulario de creación de documentos (gofre): salir, autoguardado y borrador

Leído en BO-18265. Rutas bajo `src/modules/`.

- **«Ver configuración general»** (banner de «Opciones avanzadas», desde v1.291.0; antes, enlace «Configurar más opciones»). Se oculta en presupuestos y en Verifactu (`Documents/components/TwoStepsForm/FirstStep/components/DocumentOptions/DocumentOptions.tsx:274`). Destino: `/settings/documents`.
- Sin campos tocados navega directo; con alguno tocado abre «Abandonar proceso» (`.../FirstStep/hooks/useOpenDocumentSettings.ts:45-51`). «Guardar borrador» marca `status` como tocado aunque la validación falle (`.../components/FirstStepActions.tsx:40-50`).
- **El modal tiene dos variantes** (`Documents/components/DocumentTextsProvider/DocumentTextsProvider.tsx:280-334`):
  - Creación: «¿Deseas guardar los cambios efectuados?», Guardar / Cancelar. Guardar crea un borrador y después redirige.
  - Prueba, edición y recurrente: «se perderán los cambios… ¿confirmas que deseas salir?», Aceptar / Cancelar. Aceptar solo redirige.
- En `DialogConfirm`, la X (`onCloseClick`) y el botón secundario (`onCancel`) son acciones distintas (`Modals/components/DialogConfirm.tsx:52-66`).
- **Autoguardado:** los valores se guardan en `localStorage` con prefijo `PersistFormikValues_` (`Forms/hooks/usePersistValues.ts`). Al salir con campos tocados, `AutosavingInfoModal` bloquea la navegación con «Formulario en progreso», salvo que el usuario marcara «No volver a mostrar este aviso» (`Documents/components/Autosave/AutosavingInfoModal/AutosavingInfoModal.tsx:59-89`). Toda navegación nueva desde el formulario pasa por ahí. No hay autoguardado en rectificativas, copias ni al emitir desde otro documento (`Documents/components/Autosave/AutosaveDocument.tsx:20-29`).
- `shouldRedirectAfterDraftCreation: true` hace que, tras crear, se vaya a Personalización y no al listado (`Documents/hooks/useDocumentCreate.ts:249`, y su equivalente Verifactu). **Hipótesis** sin reproducir: si «Guardar» del modal falla en la validación, la marca se queda en `true` y desvía la siguiente emisión.
- BO-389 (idea congelada) ya pedía aclarar el comportamiento de este modal.

## Valores por defecto de recargo (RE) e IRPF

Leído en BO-18253 (gofre v1.292.0). Rutas bajo `src/modules/`.

- Cada tipo de documento lee solo su recurso de `default-values` (`invoice-business`, `quote-business`, `proforma-business`, `delivery-note-business`), sin recurrir al de factura (`src/pages/quotes/create/CreateQuote.tsx`). Los valores iniciales salen de `Documents/helpers/getInitialValues/getInitialValues.ts:80-93`.
- «Primer documento» es por recurso: falta `hasCreatedFirstDocument` en sus valores (`Documents/helpers/firstDocument.ts`).
- Quién escribe a quién:
  - Primera factura emitida → retención, RE y régimen a presupuestos y proformas; **no a albaranes** (`Documents/hooks/usePreCreateDocument.ts:68-98`).
  - Primer presupuesto, proforma o albarán → solo la retención, a otros dos tipos; nunca a albaranes (`Quotes/hooks/useCreate*Submit.ts`).
  - La copia de la primera factura no se hace si `invoice-business` ya tiene retención, y un presupuesto con IRPF se la pone (`usePreCreateDocument.ts:68`) (BO-18252).
  - **Editar** un presupuesto, proforma o albarán escribe en `invoice-business` y marca `hasCreatedFirstDocument` (`Documents/Update/hooks/useUpdateDocumentSubmit.ts:103`): la primera factura real deja de ser «primera» (BO-18252).
  - **Verifactu:** cada paso a revisión guarda valores con `isFirstDocument: true` fijo y pisa recargo y comentarios en factura, y recargo en presupuestos y proformas (`Documents/hooks/verifactu/useDocumentValidateVerifactu.ts:62-65`) (BO-18252).
  - Guardar Personalización → a todos, albaranes incluidos (`Settings/services/updateDocumentSettings.ts`).
- El check de RE se pinta siempre en presupuestos, proformas y albaranes, dentro de «Opciones avanzadas» (`Documents/components/TwoStepsForm/FirstStep/FirstStep.tsx:94-98`, desde BO-12819).
- Al elegir contacto, si el check no se ha tocado y no hay proveedor electrónico, el RE pasa a ser el de la ficha del contacto (`.../components/DocumentHeader/SelectContact.tsx:138-146`).
- La API guarda por mezcla (`Object.assign`) y crea el recurso si no existe (tortilla `libs/default-values/src/default-values.service.ts`, v5.161.1).
