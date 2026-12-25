#!/bin/sh
set -eu
cd "$(dirname "$0")/.."
mkdir -p keys
# Demo-only 2048-bit RSA keys. In production, use the bank/EIS-issued keys and certificates.
openssl genpkey -algorithm RSA -pkeyopt rsa_keygen_bits:2048 -out keys/channel_private.pem
openssl pkey -in keys/channel_private.pem -pubout -out keys/channel_public.pem
openssl genpkey -algorithm RSA -pkeyopt rsa_keygen_bits:2048 -out keys/eis_private_demo_only.pem
openssl pkey -in keys/eis_private_demo_only.pem -pubout -out keys/eis_public.pem
chmod 600 keys/*private*.pem
echo "Demo keys created. Share channel_public.pem with EIS; obtain the real EIS public certificate/key for production."
