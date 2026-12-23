# Security

## Report a vulnerability

Please do not open a public issue. Use **Report a vulnerability** on the
[Security tab](https://github.com/rene-timmermans/PrinterPenguin/security/advisories/new).
Describe the version, the steps and the reply or file that causes the problem. Leave out addresses,
names and SNMP communities of your own network.

Only the [latest release](https://github.com/rene-timmermans/PrinterPenguin/releases/latest) receives fixes.

## Check a download

Releases after 0.6.0 carry a signed statement of the workflow and commit that built them:

```sh
gh attestation verify FILE --repo rene-timmermans/PrinterPenguin
```

`SHA256SUMS` in each release detects damaged downloads: `sha256sum --ignore-missing -c SHA256SUMS`.

## Good to know

- Everything a printer reports is untrusted and cannot be authenticated.
- SNMPv1 and v2c send the community as plain text to every address in the range.
- Status requests accept self-signed certificates and never carry credentials. A direct test page over
  IPPS does require a trusted certificate.
