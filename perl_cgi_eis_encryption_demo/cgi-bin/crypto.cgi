#!/usr/bin/env perl
use strict;
use warnings;
use FindBin;
use lib "$FindBin::Bin/../lib";
use CGI qw(:standard);
use MIME::Base64 qw(encode_base64);
use BankCrypto qw(create_request decrypt_response);

my $q = CGI->new;
print $q->header(-type => 'text/html', -charset => 'UTF-8');
my $action = $q->param('action') || '';
my $result = '';
my $error = '';

sub read_key {
    my ($file) = @_;
    open my $fh, '<:raw', $file or die "Cannot read $file: $!";
    local $/; my $data = <$fh>; close $fh; return $data;
}
sub esc { CGI::escapeHTML(defined $_[0] ? $_[0] : '') }
sub field { my ($name,$value,$rows) = @_; return textarea(-name=>$name,-rows=>$rows||8,-columns=>100,-default=>$value||'') }

if ($action eq 'make_request') {
    eval {
        my $channel_private = read_key("$FindBin::Bin/../keys/channel_private.pem");
        my $eis_public = read_key("$FindBin::Bin/../keys/eis_public.pem");
        my $r = create_request(
            request_json => scalar($q->param('request_json')),
            request_reference_number => scalar($q->param('request_reference_number')),
            channel_private_key => $channel_private,
            eis_public_key => $eis_public,
        );
        $result = '<h3>Encrypted request envelope</h3><pre>'.esc($r->{envelope_json}).'</pre>'
                .'<h3>HTTP header to send</h3><pre>AccessToken: '.esc($r->{access_token}).'</pre>'
                 .'<h3>Demo AES key (copy for the response-decryption test)</h3><pre>'.esc($r->{aes_key}).'</pre>'
                .'<p><b>Important:</b> this demo displays the key so you can test response decryption. Remove this display in production; retain the key only in protected server-side state, never in HTML or logs.</p>';
    };
    $error = $@ if $@;
}
elsif ($action eq 'read_response') {
    eval {
        my $eis_public = read_key("$FindBin::Bin/../keys/eis_public.pem");
        my $aes_key = scalar($q->param('aes_key'));
        my $r = decrypt_response(
            response_envelope_json => scalar($q->param('response_envelope_json')),
            aes_key => $aes_key,
            eis_public_key => $eis_public,
        );
        $result = '<h3>Decrypted response (signature verified)</h3><pre>'.esc($r->{plaintext_response}).'</pre>'
                .'<p>Signature valid: YES</p>';
    };
    $error = $@ if $@;
}
print <<'HTML';
<!doctype html><html><head><meta charset="utf-8"><title>Perl CGI AES/RSA Demo</title>
<style>
body{font:15px Arial,sans-serif;max-width:1050px;margin:30px auto;padding:0 18px;color:#222}
section{border:1px solid #ccc;border-radius:8px;padding:18px;margin:20px 0}
textarea{width:100%;font:13px monospace}input[type=text]{width:100%;padding:8px;box-sizing:border-box}
button{padding:10px 18px;background:#145da0;color:white;border:0;border-radius:5px}
pre{white-space:pre-wrap;overflow-wrap:anywhere;background:#f4f4f4;padding:12px}
.note{background:#fff6db;padding:12px}
</style></head><body><h1>Perl CGI – EIS Encryption / Digital Signature</h1>
<p>Channel-side demo implementing the attached flow: AES-256-GCM payload encryption, RSA-OAEP AES-key wrapping, and SHA256withRSA request signing.</p>
HTML
print '<p style="color:#b00020"><b>Error:</b> '.esc($error).'</p>' if $error;
print $result if $result;
print '<section><h2>1. Create encrypted request</h2><form method="post">'
    .'<input type="hidden" name="action" value="make_request">'
    .'<label>Request reference number</label><input type="text" name="request_reference_number" required value="SBIS12511190000000000001">'
    .'<p><label>Plain JSON request</label></p>'.field('request_json',qq|{"customerId":"123456789","amount":"100.00","currency":"INR"}|,10)
    .'<p><button type="submit">Encrypt and sign request</button></p></form></section>';
print '<section><h2>2. Decrypt and verify EIS response</h2>'
    .'<p class="note">Paste the 32-character AES key generated during step 1 and securely retained by your calling process, plus the complete JSON response envelope.</p>'
    .'<form method="post"><input type="hidden" name="action" value="read_response">'
    .'<label>AES key (32 characters)</label><input type="text" name="aes_key" required maxlength="32">'
    .'<p><label>EIS response envelope JSON</label></p>'.field('response_envelope_json',qq|{"RESPONSE":"BASE64_CIPHERTEXT_AND_TAG","REQUEST_REFERENCE_NUMBER":"SBIS12511190000000000001","RESPONSE_DATE":"2026-12-26 10:00:00","DIGI_SIGN":"BASE64_SIGNATURE"}|,10)
    .'<p><button type="submit">Decrypt and verify response</button></p></form></section>';
print '<p class="note">Demo only. Serve over HTTPS, restrict access, protect private keys, and do not expose AES keys or plaintext in production logs or HTML.</p></body></html>';
