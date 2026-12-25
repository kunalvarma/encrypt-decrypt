package BankCrypto;
use strict;
use warnings;
use Exporter 'import';
use MIME::Base64 qw(encode_base64 decode_base64);
use Crypt::AuthEnc::GCM qw(gcm_encrypt_authenticate gcm_decrypt_verify);
use Crypt::PK::RSA;
use Crypt::PRNG qw(random_bytes);
use JSON::PP ();

our @EXPORT_OK = qw(create_request decrypt_response);
my $JSON = JSON::PP->new->utf8->canonical;

sub _read_file {
    my ($path) = @_;
    open my $fh, '<:raw', $path or die "Cannot read key file '$path': $!";
    local $/;
    my $data = <$fh>;
    close $fh;
    return $data;
}
sub _b64e { encode_base64($_[0], '') }
sub _b64d {
    my ($s) = @_;
    die "Missing Base64 value" unless defined $s && length $s;
    $s =~ s/\s+//g;
    die "Invalid Base64 input" if $s =~ /[^A-Za-z0-9+\/=]/;
    my $decoded = decode_base64($s);
    die "Invalid Base64 length" if length($decoded) == 0;
    return $decoded;
}
sub _new_aes_key {
    # Screenshot requires a 32-character printable dynamic key, not a keygen API.
    # Generate 32 random bytes and map each byte to an alphanumeric character.
    my $alphabet = 'ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789';
    my $random = random_bytes(32);
    my $key = '';
    $key .= substr($alphabet, ord($_) % length($alphabet), 1) for split //, $random;
    die "AES key must be exactly 32 bytes" unless length($key) == 32;
    return $key;
}
sub _aes_encrypt {
    my ($plain, $key) = @_;
    # As specified in the document: IV = first 12 bytes of the 32-byte secret key.
    my $iv = substr($key, 0, 12);
    my ($ciphertext, $tag) = gcm_encrypt_authenticate('AES', $key, $iv, '', $plain);
    return _b64e($ciphertext . $tag);
}
sub _aes_decrypt {
    my ($encoded, $key) = @_;
    my $combined = _b64d($encoded);
    die "Encrypted payload is shorter than the 16-byte GCM tag"
        if length($combined) < 16;
    my $ciphertext = substr($combined, 0, length($combined) - 16);
    my $tag = substr($combined, -16);
    my $iv = substr($key, 0, 12);
    my $plain = gcm_decrypt_verify('AES', $key, $iv, '', $ciphertext, $tag);
    die "AES-GCM authentication failed (wrong key, altered payload, or incompatible IV/tag format)"
        unless defined $plain;
    return $plain;
}

sub create_request {
    my (%args) = @_;
    for my $name (qw(request_json request_reference_number channel_private_key eis_public_key)) {
        die "Missing required parameter: $name" unless defined $args{$name} && length $args{$name};
    }
    my $plain = $args{request_json};
    my $parsed = eval { $JSON->decode($plain) };
    die "Request payload must be valid JSON: $@" if $@;

    my $aes_key = _new_aes_key();
    my $encrypted_request = _aes_encrypt($plain, $aes_key);

    my $channel_private = Crypt::PK::RSA->new(\$args{channel_private_key});
    # SHA256withRSA is implemented as RSASSA-PKCS1-v1_5 + SHA-256.
    my $signature = $channel_private->sign_message($plain, 'SHA256', 'v1.5');

    my $eis_public = Crypt::PK::RSA->new(\$args{eis_public_key});
    # OAEP hash is SHA-1 here because the supplied specification says OAEP
    # but does not name the OAEP digest. Confirm this with EIS before production.
    my $encrypted_aes_key = $eis_public->encrypt($aes_key, 'oaep', 'SHA1');

    my $envelope = {
        REQUEST_REFERENCE_NUMBER => $args{request_reference_number},
        REQUEST                   => $encrypted_request,
        DIGI_SIGN                 => _b64e($signature),
    };
    return {
        envelope_json => $JSON->pretty->encode($envelope),
        access_token  => _b64e($encrypted_aes_key),
        aes_key       => $aes_key, # returned only for local demo/debug; do not log or display in production
    };
}

sub decrypt_response {
    my (%args) = @_;
    for my $name (qw(response_envelope_json aes_key eis_public_key)) {
        die "Missing required parameter: $name" unless defined $args{$name} && length $args{$name};
    }
    die "AES key must be exactly 32 bytes" unless length($args{aes_key}) == 32;
    my $outer = eval { $JSON->decode($args{response_envelope_json}) };
    die "Response envelope must be valid JSON: $@" if $@;
    die "Response envelope is missing RESPONSE" unless defined $outer->{RESPONSE};
    die "Response envelope is missing DIGI_SIGN" unless defined $outer->{DIGI_SIGN};

    my $plain = _aes_decrypt($outer->{RESPONSE}, $args{aes_key});
    my $signature = _b64d($outer->{DIGI_SIGN});
    my $eis_public = Crypt::PK::RSA->new(\$args{eis_public_key});
    my $valid = $eis_public->verify_message($signature, $plain, 'SHA256', 'v1.5');
    die "EIS digital signature verification failed" unless $valid;

    my $decoded = eval { $JSON->decode($plain) };
    # The signed plaintext may be JSON or another documented response format.
    return {
        plaintext_response => $plain,
        parsed_response    => $@ ? undef : $decoded,
        request_reference_number => $outer->{REQUEST_REFERENCE_NUMBER},
        response_date => $outer->{RESPONSE_DATE},
        signature_valid => 1,
    };
}
1;
