# Perl CGI – EIS encryption/decryption demo

This project implements the **channel side** of the attached specification.

## What it does

### Outbound request (Channel → EIS)

1. Creates a 32-character alphanumeric AES key for each request.
2. Encrypts the exact UTF-8 JSON request using AES-256-GCM, no padding.
3. Uses the first 12 bytes of the AES key as the GCM IV, exactly as the supplied document states.
4. Signs the exact plaintext JSON bytes with the Channel RSA private key using SHA-256 + RSA PKCS#1 v1.5 (`SHA256withRSA`).
5. Encrypts the AES key with the EIS RSA public key using RSA-OAEP.
6. Base64-encodes the encrypted request, signature, and encrypted AES key. The encrypted AES key is sent in the `AccessToken` HTTP header.

The JSON envelope is:
```json
{
  "REQUEST_REFERENCE_NUMBER": "SBIS...",
  "REQUEST": "<base64(ciphertext || 16-byte GCM tag)>",
  "DIGI_SIGN": "<base64(RSA signature)>"
}
```
HTTP header:
```http
AccessToken: <base64(RSA-OAEP encrypted AES key)>
```

### Inbound response (EIS → Channel)

1. Base64-decodes `RESPONSE`, treating the final 16 bytes as the GCM tag.
2. Decrypts it with the same AES key generated for that request.
3. Verifies `DIGI_SIGN` over the exact decrypted plaintext response bytes using the EIS public key and SHA-256 + RSA PKCS#1 v1.5.
4. Returns plaintext only after both GCM authentication and RSA signature verification succeed.

## Important items to confirm with EIS before connecting

The screenshots leave some wire-format details unspecified. This demo makes these explicit assumptions:

- **RSA-OAEP digest:** SHA-1 is used because the document says OAEP but does not state its digest. Confirm whether EIS expects OAEP-SHA1 or OAEP-SHA256. Change `'SHA1'` in `lib/BankCrypto.pm` if required.
- **GCM output encoding:** `REQUEST` and `RESPONSE` are Base64 of `ciphertext || 16-byte tag`. Confirm that EIS uses this ordering and does not expect separate IV/tag fields.
- **IV rule:** the document says first 12 bytes of the secret key. This is unusual. A fresh AES key is generated per request, so the IV is unique per key, but ask EIS to confirm.
- **Request signature:** SHA256withRSA normally means RSA PKCS#1 v1.5; implemented as such. Confirm exact canonical bytes (UTF-8 JSON bytes, no reformatting after signing).
- **Key input format:** this demo expects PEM RSA private/public keys. If EIS supplies an X.509 certificate, extract its public key first:
  `openssl x509 -in eis_certificate.pem -pubkey -noout > keys/eis_public.pem`
- **AES key generation:** screenshot says a 32-character plain-text dynamic key and says not to use a key-generator function. This code generates 32 cryptographically random bytes and maps them to 32 alphanumeric characters. It does not call an AES key-generator API.

## Requirements

- Perl 5.20+ recommended
- OpenSSL CLI (only for generating demo keys / extracting public keys)
- Perl modules:
  - `CryptX` (provides `Crypt::AuthEnc::GCM`, `Crypt::PK::RSA`, `Crypt::PRNG`)
  - `JSON::PP`
  - `CGI`
  - `MIME::Base64`

Install modules (example):
```bash
cpanm CryptX CGI
```
`JSON::PP` and `MIME::Base64` are commonly included with Perl distributions.

## Setup

1. Unzip the project into a web server directory.
2. Install the Perl modules above.
3. Generate local test keys:
   ```bash
   chmod +x scripts/generate_demo_keys.sh
   ./scripts/generate_demo_keys.sh
   ```
4. Configure Apache CGI, for example:
   ```apache
   ScriptAlias /cgi-bin/ "/var/www/eis-crypto/cgi-bin/"
   <Directory "/var/www/eis-crypto/cgi-bin">
       Options +ExecCGI
       AddHandler cgi-script .cgi
       Require all granted
   </Directory>
   ```
5. Copy the project `lib` and `keys` directories so the relative paths remain:
   ```
   project/
     cgi-bin/crypto.cgi
     lib/BankCrypto.pm
     keys/channel_private.pem
     keys/eis_public.pem
   ```
6. Make the CGI executable:
   ```bash
   chmod 755 cgi-bin/crypto.cgi
   ```
7. Open the CGI URL in a browser.

## Key ownership

| Key | Used by channel for | Private key stays with |
|---|---|---|
| Channel private key | Sign outbound request | Channel |
| Channel public key | EIS verifies request signature | Shared with EIS |
| EIS public key | Encrypt AES key; verify EIS response signature | Shared with channel |
| EIS private key | EIS decrypts AES key; signs response | EIS |

`eis_private_demo_only.pem` is generated only to support local experiments; the channel application must never have or use the EIS private key.

## Local crypto test

The CGI page creates outbound requests and decrypts actual EIS responses. The generated demo keys alone do not implement an EIS server. For an end-to-end local test, a separate test provider would need to:
- decrypt `AccessToken` using `eis_private_demo_only.pem`;
- decrypt `REQUEST` with AES-GCM;
- verify `DIGI_SIGN` using `channel_public.pem`;
- create and sign a plaintext response with `eis_private_demo_only.pem`;
- encrypt that response with the same AES key.

## Production security checklist

- Use HTTPS only.
- Keep private keys outside the web root with restrictive OS permissions.
- Do not print, log, or return the AES key in production.
- Store each request's AES key securely and correlate it with `REQUEST_REFERENCE_NUMBER` until the response arrives. This demo form asks you to paste it for response decryption; a real application needs protected server-side state or an upstream request process.
- Add authentication/authorization to the CGI page; do not expose a public crypto console.
- Limit request/response sizes and validate the reference number format.
- Never disable GCM tag verification or RSA signature verification.
- Do not use demo keys for a real bank integration.
