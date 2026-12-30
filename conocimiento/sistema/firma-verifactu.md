# Firma del otorgamiento de representación Verifactu

Cómo un negocio pasa a Verifactu firmando el contrato de representación con OTP por SMS. Código leído en tortilla `v5.161.1` y gofre `v1.289.2` (2026-12-16, BO-18168).

## Flujo

1. **gofre**, *Configuración > Verifactu* (`src/pages/settings/verifactu/Verifactu.tsx`): el formulario pide prefijo y móvil. Por defecto los rellena con `business.phoneNumber` (`src/modules/Verifactu/VerifactuConnect/hooks/useVerifactuConnectForm.ts:27-37`), pero el usuario puede cambiarlo, y ese número no se guarda en ningún sitio de la base de datos. Al enviar: `POST /business-contracts/start-signature-process` con `{mobile, afterSignRedirectUrl}` (`VerifactuConnectionDialog.tsx:60-71`). Si la respuesta trae `signUrl`, redirige a ella (`hooks/useConnectVerifactu.ts:23-26`).
2. **tortilla**, `BusinessContractsController.startSignatureProcess` (`modules/business-contracts/src/entry-points/business-contracts.controller.ts:36-61`): exige `isVerifactu() || isSelectedToSignVerifactu()` y `!sendElectronicDocument`. Toma el email, el nombre y los apellidos del **usuario** y el móvil del cuerpo (validado solo en formato E.164, `entry-points/dtos/start-signature-process-request.dto.ts:13-18`).
3. `StartSignatureProcessUseCase` (`application/start-signature-process/start-signature-process.use-case.ts:33-75`): sube el PDF de persona física o jurídica según el NIF, con caducidad de 30 días (`:52-54`). Después inicia el job y espera el enlace de firma (hasta 5 reintentos ante un 406, `document-sign-team-system.service.ts:139-170`). **Solo entonces** guarda `business.verifactuConsentDocumentId = hubId` (`:68-69`). Cada reintento crea un documento nuevo y sustituye el hubId anterior.
4. **TS Digital Signature** (servicio de firma de TeamSystem, `…/document-sign-ts-api.client.ts`, firmante `FES_REMOTA_OTP` / `otp`, `:72-80`) es quien **envía el SMS** cuando el usuario está en su página. Billin no ve ese envío.
5. TS Digital llama a `POST /business-contracts/signature-callback/:businessId` (público) en cada cambio de estado. `ReceiveContractSignatureUseCase` (`application/receive-contract-signature/receive-contract-signature.use-case.ts:32-58`) solo actúa con `Firmato` y si el hubId coincide con el guardado. Entonces pone `electronicDocumentProvider=VERIFACTU`, `verifactuSignedAt` y `sendElectronicDocument=true`, crea la serie rectificativa `R<año>`, **borra los borradores de factura** y bloquea las recurrentes de factura convirtiéndolas en recurrentes Verifactu.

## Estado en datos

| Situación | `verifactuSelectedToSign` | `verifactuConsentDocumentId` | `sendElectronicDocument` | `verifactuSignedAt` |
|---|---|---|---|---|
| Firma no iniciada | true | null | null | null |
| Firma iniciada, sin completar | true | hubId del **último** intento | null | null |
| Firmado | true | hubId | true | fecha |

`electronicDocumentProvider` y `sendElectronicDocument` se ven en `search_entity business-users {"user":…}` (incluye el negocio entero).

## Estados de TS Digital (callbacks)

`Caricato` (subido) → `Elaborazione` (en proceso) → `Alla_Firma` (pendiente de firma) → `Firmato` (firmado) | `Rifiutato` (rechazado) | `Scaduto` (caducado). Mapa completo: `…/helpers/map-signing-document-status-to-document-status.ts`.

- Los tres primeros callbacks llegan **siempre con 400** `hubId does not match business document`, porque llegan antes del guardado del paso 3. Es normal: no son el fallo.
- `Rifiutato` y `Scaduto` responden 400 `Signature process was not completed successfully` o `hubId does not match`. Tampoco se guardan.
- Un `Firmato` repetido responde 400 `Document already marked as signed`, sin efecto.
- Nada de esto queda guardado: el único rastro del proceso son los logs.

## Riesgos conocidos

- **Firma desde un intento antiguo (hipótesis, sin caso observado):** si el usuario reintenta y firma con el SMS o enlace anterior, el `Firmato` llega con un hubId que ya no coincide → 400 y el negocio no se activa aunque haya firmado. Señal: callback `Firmato` con 400 `hubId does not match business document`.
- Soporte no puede saber si el OTP se envió: `getDocumentDetails` (`document-sign-team-system.service.ts:172-201`) no está expuesto en `/admin`. Hay que preguntar a TS Digital con el hubId.

## Volumen de referencia

Entre 5 y 9 procesos iniciados al día y entre 0 y 5 `Firmato` en la plataforma (del 9 al 15 de diciembre de 2026). Aproximadamente la mitad no se completa el mismo día.
