---
area: emision-verifactu
version_leida: development tortilla 688b51ac7 (2026-12-15), gofre f6f61583 (2026-12-16)
ultima_revision: 2026-12-16
---

# Emisión de facturas Verifactu, borradores y acciones en lote

Leído en el refinamiento de BO-18139. Las líneas son de development; compruébalas antes de apoyarte en ellas.

## Segmento fiscal

- `Business.isBAI()`: provincia en `provincesBai`. `isVerifactu()`: provincia no BAI ni Navarra y `electronicDocumentProvider === 'VERIFACTU'`. `isElectronicDocumentConnected()`: `sendElectronicDocument` y BAI o Verifactu (`libs/entities/src/business/models/business.entity.ts:242-279`).
- gofre: `src/modules/Business/businessUtils.ts:15-50`, `src/modules/Business/hooks/useVerifactuHooks.ts:12-50`.
- **Verifactu usa la entidad `Invoice` (tabla `invoice`, Gen 3, `modules/invoices`)**; BAI, Navarra y no conectados usan `Document` legacy (`POST /document-drafts/:id/issue`, `apps/tortilla-api/src/document/controllers/document-draft.controller.ts:188-248`). El borrador Verifactu ya es una fila `invoice` en `DRAFT`; emitir mantiene el id.
- La pestaña Borradores Verifactu solo existe si está conectado (`gofre src/pages/verifactu/list/VerifactuList.tsx:229-233`).

## Emitir un borrador (Verifactu)

- `PUT /invoices/draft/submit/:invoiceId` (`modules/invoices/src/entry-points/invoice.command.controller.ts:236-265`): scopes `subscription::editor` + `document::create`, `OnlyVerifactuConnectedGuard`, `@AddSourceToContext()` (pone `source` en `RequestContext` desde el cuerpo), `asyncMode: true`.
- **El cuerpo es el formulario completo**, no solo el id (`modules/invoices/src/application/submit-draft-invoice/submit-standard-draft-invoice.input.ts:15-55`). El borrador guardado solo se usa como base.
- `SubmitStandardDraftInvoiceUseCase.execute` (`…/submit-standard-draft-invoice.use-case.ts:48-80`): `invoice.issue()` (fecha = hoy, `invoice.model.ts:269-285`) → validación remota TeamSystem → si `dryRun` o `ko` devuelve `ValidateInvoiceOutput` → transacción (`:94-124`: número atómico, QR, guardado, `TaxAuthorityAsyncJob IN_PROGRESS`) → envío a TeamSystem tras el commit (si falla, el cron reintenta).
- `getDraft` (`:195-209`) comprueba `DRAFT` fuera de la transacción y la transacción no lo revalida: posible doble emisión concurrente (**hipótesis**, sin reproducir).
- Numeración: `UPDATE document_serie … RETURNING last_number` (`modules/invoices/src/infrastructure/repositories/invoice.repository.ts:246-268`); bloquea la serie hasta commit. Índice único → `duplicate_invoice_number`.
- `?dry=true` existe en crear, corregir, etc. (`invoice.command.controller.ts:145,387,512…`), no en `draft/submit`; el caso de uso sí admite `dryRun`.
- **Los borradores no tienen número**: se guarda `invoiceNumber = 0` (`modules/invoices/src/application/services/invoice.service.ts:777-798`) y `fullInvoiceNumber` sale igual en todos los de una serie (serie + ceros). No sirve para distinguirlos.
- Sin spec unitario del caso de uso; el cliente e2e tiene `issueDraft` sin uso.
- Duración observada: ~0,9–1,4 s por petición (4 muestras en producción, 2026-12-15).

## Hacienda: «Pendiente» y notificaciones

- `taxAuthority.status`: `NOT_REGISTERED` (por defecto), `ERROR`, `REGISTERED`, `REGISTERED_WITH_ERRORS`, `REJECTED`, `UNKNOWN` (`modules/invoices/src/domain/models/types/tax-authority-status.enum.ts`).
- Cron `TAX_AUTHORITY_ASYNC_JOBS_PENDING_CHECKER` (BullMQ, cada minuto) → `BUSINESS_WITH_PENDING_TAX_AUTHORITY_JOBS` → `modules/invoices/src/entry-points/subscribers/business-with-pending-tax-authority-jobs.subscriber.ts:55-115`.
- gofre pinta «Pendiente» para `NOT_REGISTERED`/`ERROR` (`src/modules/Documents/BaiSubmission/components/Resume/DigitalStatusTag.tsx:27-39`; mapeo `src/modules/Documents/Detail/helpers/normalizeVerifactuTaxAuthorityToDocument.ts:33-50`).
- Al llegar `TAX_INVOICE_REGISTERED` se crea un `UserNotification` por usuario del negocio (`libs/user-notifications/src/business-notifications.subscriber.ts:100-126`).
- tortilla no envía huella previa: se infiere que TeamSystem encadena. La API batch de TeamSystem está en el cliente, pero el servicio lanza «Not implemented» (`teamsystem-verifactu.service.ts:328-348`).

## Modal de Hacienda (gofre)

- `CONFIRM_ELECTRONIC_PROVIDER_SUBMISSION` (Verifactu) y `CONFIRM_BAI_SUBMISSION` (BAI), mismos textos (`src/translations/messages.json:1151-1155`). Se omite con el flag de usuario `HIDE_BAI_SENDING_WARNING` (reutilizado para Verifactu) y en facturas de prueba (`src/modules/Documents/hooks/verifactu/useDocumentCreateVerifactu.ts:96-99`).

## Acciones en lote: envío múltiple como plantilla

- gofre: botón con contador `useSendMultipleBulkAction.tsx:17-38`; máximo 50 (`src/modules/Documents/List/constants.ts:1`); al superar el máximo **no bloquea la selección**, deshabilita y hace parpadear el botón (`src/modules/Ui/DataTable/DataTableSelectedActions.tsx:100-120`). API de acciones en `DataTable.models.ts:66-81`. Con «Seleccionar todos» la web solo ve las filas cargadas: la selección viaja como filtro (ver abajo).
- Pantalla `src/pages/documents/send-multiple/SendMultiple.tsx`; módulo `src/modules/Documents/SendMultiple/` (validación en API, 8 visibles + «ver más» en cliente). La web **no consulta** `/tasks/:id`: navega tras recibir `taskId`.
- tortilla: `POST /documents-send/bulk/validate` y `/bulk` (`apps/tortilla-api/src/document/controllers/document-send.controller.ts:44-134`), límite 50, devuelve `{taskId}`.
- **AsyncTask**: el orquestador ejecuta `steps` (array exterior) en secuencia y los hijos de cada paso en paralelo (`libs/async-tasks/src/async-task-actions/services/async-task-action.orchestator.ts:45-51,86-92`). `advanceParentOnChildFailure` permite seguir tras un fallo (`libs/async-tasks/src/services/async-task.subscriber.ts:89-117`). `GET /tasks/:id` busca solo por id, sin filtrar por negocio (`apps/tortilla-api/src/async-task/async-task/async-task.controller.ts:12-23`).
- **«Seleccionar los N elementos» (selección invertida) en acciones en lote** (development `688b51ac7` / `f6f61583`, 2026-12-17):
  - gofre: `state` `{ selectionInverted, excludedDocumentIds, totalCount, filters }` (`src/modules/Documents/List/helpers/navigateToSend.ts:37-53,92-128`); query `query[id][$nin]` + filtros del listado (`SendMultiple/services/buildBulkSendQueryString.ts:29-78`; `src/modules/App/queries/buildBaseIdsQuery.ts:9-15` manda `['']` si no hay ids). Contador = `totalCount - desmarcados` (`DataTableSelectedActions.tsx:70-72`). `shouldHideOnInverted` oculta una acción con esta selección.
  - tortilla: `validate` recibe filtros (`DocumentBulkActionQueryDto`, `libs/entities/src/document/dtos/document-bulk-action-query.dto.ts:35-78`), cuenta, aplica el límite sobre lo resuelto y devuelve ids (`libs/document-send/src/services/document-send.services.ts:104-126,209-248`); `bulk` recibe los ids confirmados con `$in`.
  - Pestaña Borradores Verifactu: listado `GET /invoices/drafts` (`modules/invoices/src/entry-points/invoice.query.controller.ts:130-145`; fuerza `type` y pasa `search`: `transformers/invoice-draft-list-dto.transformer.ts:28-45`; fuerza `owner` y `status`: `get-list-invoice-draft.use-case.ts:42-56`). Su filtro de fecha es `updatedAt` solo si gofre pasa `DocumentKind.INVOICE_DRAFT` a `buildVerifactuFiltersQuery` (`src/modules/Documents/helpers/buildVerifactuFiltersQuery.ts:149-150`).
  - Borrado masivo de borradores (`DELETE /invoices/draft`, `invoice.command.controller.ts:429-446`) ya admite selección invertida. **Hipótesis** (sin reproducir): no aplica la búsqueda de texto (`invoices-delete-dto.transformer.ts:10-28` solo toma `dto.query`) y gofre manda la fecha como `issuedDate` (`Delete/services/deleteVerifactuDocuments.ts:34`), así que «marcar todos» con búsqueda podría borrar borradores que no se veían. Confirmar en soporte. Visto en el refinamiento de BO-18139.
- Plan: el envío múltiple no está en el plan básico (`gofre …/useBulkSendMultipleInvoicesEnabled.ts:5-8`; scope `document-bulk-send::enable`).

## Otros

- La app móvil carga la misma SPA en WebView (`gofre src/utils/native/isNativeApp.ts:1-10`).
- gofre tiene un solo idioma (`es`) en `src/translations/messages.json`, ordenado con `npm run i18n:sort`.
- Tests de gofre: `npm test` desactivado en `package.json:21-24`; cómo se ejecutan hoy, sin comprobar.
