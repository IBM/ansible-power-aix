# Ansible Role: ipsec
The [IBM Power Systems AIX](../../README.md) collection provides an 
[Ansible role](https://docs.ansible.com/ansible/latest/user_guide/playbooks_reuse_roles.html), 
referred to as `ipsec`, which assists in automating ipsec tunnel management.

For guides and reference, see the [Docs Site](https://ibm.github.io/ansible-power-aix/roles.html).

## Requirements

- AIX 7.1 or later
- Root or sudo access
- IPsec subsystem installed on AIX
- Valid IPsec configuration XML file

## Role Variables


Available variables are listed below, along with default values:

<table>
    <thead>
        <tr>
            <th colspan="6"> Role Variables </th>
        </tr>
    </thead>
    <tbody>
        <tr>
            <td><b> Variable </b></td>
            <td><b> Suboptions </b></td>
            <td><b> Required </b></td>
            <td><b> Default </b></td>
            <td><b> Choices </b></td>
            <td><b> Comments </b></td>
        </tr>
        <tr>
            <td><b> ipsec_action </b></td>
            <td>  </td>
            <td> true </td>
            <td> status </td>
            <td> up, down, status </td>
            <td> 
                Action to perform: bringup the tunnel, bring down the tunnel, get tunnel status on a system
            </td>
        </tr>
        <tr>
            <td><b> ipsec_config_file </b></td>
            <td>  </td>
            <td> false </td>
            <td> /etc/ipsec/tunnel_config.xml </td>
            <td>  </td>
            <td>
                Path to the IPsec XML configuration file on the remote host.
                When <b>ipsec_generate_config</b> is true this file is written by the role.
                When false the file must already exist at this path.
            </td>
        </tr>
        <tr>
            <td><b> ipsec_generate_config </b></td>
            <td>  </td>
            <td> false </td>
            <td> false </td>
            <td> true, false </td>
            <td>
                When true, generate the AIX_VPN XML file from
                <b>ipsec_ike_tunnels</b> and <b>ipsec_data_tunnels</b> before bringing
                up the tunnel. Set to false to supply a pre-built XML file manually.
            </td>
        </tr>
        <tr>
            <td><b> ipsec_ike_tunnels </b></td>
            <td>  </td>
            <td> false </td>
            <td> [] </td>
            <td>  </td>
            <td>
                List of IKE (Phase 1) tunnel definitions.
                Required when <b>ipsec_generate_config</b> is true.
            </td>
        </tr>
        <tr>
            <td>  </td>
            <td><b> name </b></td>
            <td> true </td>
            <td>  </td>
            <td>  </td>
            <td> Unique name for this IKE (Phase 1) tunnel. </td>
        </tr>
        <tr>
            <td>  </td>
            <td><b> protection_ref </b></td>
            <td> true </td>
            <td>  </td>
            <td>  </td>
            <td> Name of the IKEProtection policy to use for this tunnel. </td>
        </tr>
        <tr>
            <td>  </td>
            <td><b> local_ip </b></td>
            <td> true </td>
            <td>  </td>
            <td>  </td>
            <td> Local endpoint IP address. </td>
        </tr>
        <tr>
            <td>  </td>
            <td><b> remote_ip </b></td>
            <td> true* </td>
            <td>  </td>
            <td>  </td>
            <td> Remote peer IP address. Not required when <b>remote_id_type</b> is <i>ike_group</i>. </td>
        </tr>
        <tr>
            <td>  </td>
            <td><b> preshared_key </b></td>
            <td> true* </td>
            <td>  </td>
            <td>  </td>
            <td>
                Pre-shared key value. Required when
                <b>auth_method</b> is <i>Preshared_key</i>.
            </td>
        </tr>
        <tr>
            <td>  </td>
            <td><b> auth_method </b></td>
            <td> false </td>
            <td> Preshared_key </td>
            <td>
                Preshared_key,
                RSA_signatures,
                GSSAPI_Krb5,
                ECDSA256_signatures
            </td>
            <td> Authentication method for the IKE tunnel. </td>
        </tr>
        <tr>
            <td>  </td>
            <td><b> preshared_key_format </b></td>
            <td> false </td>
            <td> ASCII </td>
            <td>
                ASCII,
                Hex
            </td>
            <td>
                Format of the pre-shared key value. Default is <i>ASCII</i>, which
                treats <b>preshared_key</b> as a plain-text passphrase (minimum 8
                characters). Set to <i>Hex</i> only when supplying a raw hex string
                (minimum 16 hex digits). <b>Warning:</b> a plain-text passphrase
                supplied with <i>Hex</i> format will be misinterpreted by
                <code>ikedb</code>, causing silent IKE authentication failure.
            </td>
        </tr>
        <tr>
            <td>  </td>
            <td><b> local_id_type </b></td>
            <td> false </td>
            <td> ipv4 </td>
            <td>
                ipv4, ipv6, fqdn, user_fqdn, asn1_dn, keyid,
                ipv4_subnet, ipv6_subnet
            </td>
            <td>
                Local identity type. When set to <i>fqdn</i>, set <b>local_fqdn</b>.
                When set to <i>user_fqdn</i>, set <b>local_user_fqdn</b>.
                When set to <i>asn1_dn</i>, set <b>local_asn1_dn</b>.
            </td>
        </tr>
        <tr>
            <td>  </td>
            <td><b> local_fqdn </b></td>
            <td> false </td>
            <td>  </td>
            <td>  </td>
            <td> Local FQDN string. Used when <b>local_id_type</b> is <i>fqdn</i>. </td>
        </tr>
        <tr>
            <td>  </td>
            <td><b> local_user_fqdn </b></td>
            <td> false </td>
            <td>  </td>
            <td>  </td>
            <td> Local user FQDN (email format). Used when <b>local_id_type</b> is <i>user_fqdn</i>. </td>
        </tr>
        <tr>
            <td>  </td>
            <td><b> local_asn1_dn </b></td>
            <td> false </td>
            <td>  </td>
            <td>  </td>
            <td> Local ASN.1 Distinguished Name. Used when <b>local_id_type</b> is <i>asn1_dn</i>. </td>
        </tr>
        <tr>
            <td>  </td>
            <td><b> remote_id_type </b></td>
            <td> false </td>
            <td> ipv4 </td>
            <td>
                ipv4, ipv6, fqdn, user_fqdn, asn1_dn, keyid,
                ipv4_subnet, ipv6_subnet, ike_group
            </td>
            <td>
                Remote identity type. When set to <i>fqdn</i>, set <b>remote_fqdn</b>.
                When set to <i>user_fqdn</i>, set <b>remote_user_fqdn</b>.
                When set to <i>asn1_dn</i>, set <b>remote_asn1_dn</b>.
            </td>
        </tr>
        <tr>
            <td>  </td>
            <td><b> remote_fqdn </b></td>
            <td> false </td>
            <td>  </td>
            <td>  </td>
            <td> Remote FQDN string. Used when <b>remote_id_type</b> is <i>fqdn</i>. </td>
        </tr>
        <tr>
            <td>  </td>
            <td><b> remote_user_fqdn </b></td>
            <td> false </td>
            <td>  </td>
            <td>  </td>
            <td> Remote user FQDN. Used when <b>remote_id_type</b> is <i>user_fqdn</i>. </td>
        </tr>
        <tr>
            <td>  </td>
            <td><b> remote_asn1_dn </b></td>
            <td> false </td>
            <td>  </td>
            <td>  </td>
            <td> Remote ASN.1 Distinguished Name. Used when <b>remote_id_type</b> is <i>asn1_dn</i>. </td>
        </tr>
        <tr>
            <td>  </td>
            <td><b> ike_version </b></td>
            <td> false </td>
            <td> 1 </td>
            <td> 1, 2 </td>
            <td>
                IKE protocol version. Default is <i>1</i> (matches the AIX schema
                default). Set to <i>2</i> for all new deployments — IKEv2 is
                recommended per RFC 9395. When set to <i>2</i>, the
                <b>ike_prf</b> attribute is also emitted in the
                <code>IKETransform</code> block.
            </td>
        </tr>
        <tr>
            <td>  </td>
            <td><b> ike_role </b></td>
            <td> false </td>
            <td> Both </td>
            <td>
                Initiator,
                Responder,
                Both,
                Neither
            </td>
            <td> IKE SA connection role. </td>
        </tr>
        <tr>
            <td>  </td>
            <td><b> ike_key_overlap </b></td>
            <td> false </td>
            <td> 5 </td>
            <td>  </td>
            <td> Phase 1 SA rekey threshold as a percentage of key lifetime. Range: 1–90. </td>
        </tr>
        <tr>
            <td>  </td>
            <td><b> ike_encryption </b></td>
            <td> false </td>
            <td> AES-CBC-256 </td>
            <td>
                DES-CBC,
                3DES-CBC,
                AES-CBC-128,
                AES-CBC-192,
                AES-CBC-256
            </td>
            <td> IKE encryption algorithm. </td>
        </tr>
        <tr>
            <td>  </td>
            <td><b> ike_hash </b></td>
            <td> false </td>
            <td> AES_XCBC </td>
            <td>
                MD5,
                SHA,
                AES_XCBC,
                SHA2_256,
                SHA2_512
            </td>
            <td> IKE hash (integrity) algorithm. </td>
        </tr>
        <tr>
            <td>  </td>
            <td><b> ike_dh_group </b></td>
            <td> false </td>
            <td> 2 </td>
            <td> 1, 2, 5, 14, 19, 20, 21, 24 </td>
            <td> Diffie-Hellman group for key exchange. </td>
        </tr>
        <tr>
            <td>  </td>
            <td><b> ike_prf </b></td>
            <td> false </td>
            <td> NONE </td>
            <td>
                PRF_HMAC_MD5,
                PRF_HMAC_SHA1,
                PRF_AES_XCBC,
                PRF_SHA2_256,
                PRF_SHA2_512,
                NONE
            </td>
            <td>
                Pseudo-Random Function for IKEv2. Default is <i>NONE</i>, which
                causes AIX to use the integrity hash algorithm as the PRF —
                the correct behaviour per RFC 5996. Set explicitly only when
                the peer requires a specific PRF that differs from the hash
                (e.g. <i>PRF_AES_XCBC</i> when <b>ike_hash</b> is
                <i>AES_XCBC</i>). <b>Do not mix algorithm families</b>: pairing
                <i>AES_XCBC</i> hash with <i>PRF_HMAC_MD5</i> produces an
                incompatible IKEv2 transform that peers will reject.
            </td>
        </tr>
        <tr>
            <td>  </td>
            <td><b> ike_key_refresh_minutes </b></td>
            <td> false </td>
            <td> 1440 </td>
            <td>  </td>
            <td> Phase 1 SA rekey interval in minutes. Recommended value: 1440 (24 hours). </td>
        </tr>
        <tr>
            <td>  </td>
            <td><b> ike_auto_start </b></td>
            <td> false </td>
            <td>  </td>
            <td> Yes, No </td>
            <td> If set to <i>Yes</i>, the IKE tunnel starts automatically after the IKE protection is started. </td>
        </tr>
        <tr>
            <td>  </td>
            <td><b> make_rule_with_optional_ip </b></td>
            <td> false </td>
            <td> Yes </td>
            <td> Yes, No </td>
            <td> Whether to create an optional IP filter rule for this tunnel. </td>
        </tr>
        <tr>
            <td>  </td>
            <td><b> ike_xcng_mode </b></td>
            <td> false </td>
            <td>  </td>
            <td>
                Main,
                Aggressive,
                None
            </td>
            <td>
                IKE exchange mode. <i>Main</i> and <i>Aggressive</i> apply to IKEv1 only;
                with <b>ike_version</b> <i>2</i> omit this key or set it to <i>None</i>.
            </td>
        </tr>
        <tr>
            <td>  </td>
            <td><b> ike_flags_use_crl </b></td>
            <td> false </td>
            <td>  </td>
            <td> Yes, No </td>
            <td>
                Whether to use Certificate Revocation List (CRL) checking during
                authentication. Only relevant when <b>auth_method</b> is
                <i>RSA_signatures</i>.
            </td>
        </tr>
        <tr>
            <td>  </td>
            <td><b> local_prefix_length </b></td>
            <td> true* </td>
            <td>  </td>
            <td>  </td>
            <td>
                Prefix length of <b>local_ip</b>. Required when <b>local_id_type</b> is a subnet.
            </td>
        </tr>
        <tr>
            <td>  </td>
            <td><b> remote_prefix_length </b></td>
            <td> true* </td>
            <td>  </td>
            <td>  </td>
            <td>
                Prefix length of <b>remote_ip</b>. Required when <b>remote_id_type</b> is a subnet.
            </td>
        </tr>
        <tr>
            <td>  </td>
            <td><b> local_keyid </b></td>
            <td> true* </td>
            <td>  </td>
            <td>  </td>
            <td>
                Local KEYID value. Required when <b>local_id_type</b> is <i>keyid</i>.
            </td>
        </tr>
        <tr>
            <td>  </td>
            <td><b> remote_keyid </b></td>
            <td> true* </td>
            <td>  </td>
            <td>  </td>
            <td>
                Remote KEYID value. Required when <b>remote_id_type</b> is <i>keyid</i>.
            </td>
        </tr>
        <tr>
            <td>  </td>
            <td><b> remote_ike_group </b></td>
            <td> true* </td>
            <td>  </td>
            <td>  </td>
            <td>
                Name of an entry in <b>ipsec_ike_groups</b>. Required when <b>remote_id_type</b> is <i>ike_group</i>.
            </td>
        </tr>
        <tr>
            <td>  </td>
            <td><b> local_id_include_ip </b></td>
            <td> false </td>
            <td> false </td>
            <td> true, false </td>
            <td>
                Also write <b>local_ip</b> inside a local <i>fqdn</i> identity. Other name-based identities always carry it.
            </td>
        </tr>
        <tr>
            <td>  </td>
            <td><b> preshared_key_ids </b></td>
            <td> false </td>
            <td>  </td>
            <td>  </td>
            <td>
                List of identities to map <b>preshared_key</b> to; one IKEPresharedKey block is written per entry, replacing the default two IP-based blocks. Each entry has <b>type</b> (a <b>local_id_type</b> value), <b>value</b>, and <b>prefix_length</b> for a subnet. Aggressive mode with a name-based identity needs an entry for that name. Required with Preshared_key when there is no <b>remote_ip</b>.
            </td>
        </tr>
        <tr>
            <td>  </td>
            <td><b> ike_transforms </b></td>
            <td> false </td>
            <td>  </td>
            <td>  </td>
            <td>
                List of IKETransforms offered by this protection, in preference order. Each entry takes <b>auth_method</b>, <b>ike_encryption</b>, <b>ike_hash</b>, <b>ike_dh_group</b>, <b>ike_prf</b> and <b>ike_key_refresh_minutes</b>. When set, those keys must not be set on the tunnel itself.
            </td>
        </tr>
        <tr>
            <td>  </td>
            <td><b> ike_responder_key_refresh_max_minutes </b></td>
            <td> false </td>
            <td> not set </td>
            <td>  </td>
            <td>
                Longest phase 1 key lifetime accepted as responder, in minutes.
            </td>
        </tr>
        <tr>
            <td>  </td>
            <td><b> ike_responder_key_refresh_min_minutes </b></td>
            <td> false </td>
            <td> not set </td>
            <td>  </td>
            <td>
                Shortest phase 1 key lifetime accepted as responder, in minutes.
            </td>
        </tr>
        <tr>
            <td>  </td>
            <td><b> ike_responder_key_refresh_max_kb </b></td>
            <td> false </td>
            <td> not set </td>
            <td>  </td>
            <td>
                Largest phase 1 key lifetime accepted as responder, in KB.
            </td>
        </tr>
        <tr>
            <td>  </td>
            <td><b> ike_responder_key_refresh_min_kb </b></td>
            <td> false </td>
            <td> not set </td>
            <td>  </td>
            <td>
                Smallest phase 1 key lifetime accepted as responder, in KB.
            </td>
        </tr>
        <tr>
            <td>  </td>
            <td><b> ike_ipsec_default_protection_ref </b></td>
            <td> false </td>
            <td> not set </td>
            <td>  </td>
            <td>
                <b>protection_ref</b> of a data tunnel to use as the default protection.
            </td>
        </tr>
        <tr>
            <td>  </td>
            <td><b> ike_ipsec_default_allowed_types </b></td>
            <td> false </td>
            <td> not set </td>
            <td>  </td>
            <td>
                Identity types allowed to use the default protection, as a list or a space-separated string. Tokens are Local_ or Remote_ followed by IPV4_Address, IPV6_Address, IPV4_Subnet, IPV6_Subnet, IPV4_Address_Range or IPV6_Address_Range.
            </td>
        </tr>
        <tr>
            <td><b> ipsec_data_tunnels </b></td>
            <td>  </td>
            <td> false </td>
            <td> [] </td>
            <td>  </td>
            <td>
                List of IPSec (Phase 2) data tunnel definitions.
                Required when <b>ipsec_generate_config</b> is true.
            </td>
        </tr>
        <tr>
            <td>  </td>
            <td><b> name </b></td>
            <td> true </td>
            <td>  </td>
            <td>  </td>
            <td> Unique name for this IPSec (Phase 2) data tunnel. </td>
        </tr>
        <tr>
            <td>  </td>
            <td><b> ike_tunnel_ref </b></td>
            <td> true </td>
            <td>  </td>
            <td>  </td>
            <td>
                Name of the IKE (Phase 1) tunnel that manages keys for this data tunnel.
                Must match a <b>name</b> entry in <b>ipsec_ike_tunnels</b>.
            </td>
        </tr>
        <tr>
            <td>  </td>
            <td><b> protection_ref </b></td>
            <td> true </td>
            <td>  </td>
            <td>  </td>
            <td> Name of the IPSecProtection policy to use. </td>
        </tr>
        <tr>
            <td>  </td>
            <td><b> proposal_ref </b></td>
            <td> true </td>
            <td>  </td>
            <td>  </td>
            <td>
                Name of the IPSecProposal (crypto suite) to use. If the name is not in
                <b>ipsec_proposals</b>, the proposal is built from the keys on this data
                tunnel. Several proposals can be given as a list or a space-separated
                string; each of them must then be in <b>ipsec_proposals</b>.
            </td>
        </tr>
        <tr>
            <td>  </td>
            <td><b> local_ip </b></td>
            <td> true </td>
            <td>  </td>
            <td>  </td>
            <td> Local traffic selector start IP address. </td>
        </tr>
        <tr>
            <td>  </td>
            <td><b> remote_ip </b></td>
            <td> true* </td>
            <td>  </td>
            <td>  </td>
            <td> Remote traffic selector start IP address. Not required when <b>remote_id_type</b> is <i>ike_group</i>. </td>
        </tr>
        <tr>
            <td>  </td>
            <td><b> local_ip_to </b></td>
            <td> false </td>
            <td> = local_ip </td>
            <td>  </td>
            <td> Local traffic selector end IP. Defaults to <b>local_ip</b> for a single host. </td>
        </tr>
        <tr>
            <td>  </td>
            <td><b> remote_ip_to </b></td>
            <td> false </td>
            <td> = remote_ip </td>
            <td>  </td>
            <td> Remote traffic selector end IP. Defaults to <b>remote_ip</b> for a single host. </td>
        </tr>
        <tr>
            <td>  </td>
            <td><b> local_id_type </b></td>
            <td> false </td>
            <td> ipv4_range </td>
            <td>
                ipv4_range,
                ipv6_range,
                ipv4,
                ipv6,
                ipv4_subnet,
                ipv6_subnet
            </td>
            <td> Local traffic selector address type. Subnets need <b>local_prefix_length</b>. </td>
        </tr>
        <tr>
            <td>  </td>
            <td><b> remote_id_type </b></td>
            <td> false </td>
            <td> ipv4_range </td>
            <td>
                ipv4_range,
                ipv6_range,
                ipv4,
                ipv6,
                ipv4_subnet,
                ipv6_subnet,
                ike_group
            </td>
            <td> Remote traffic selector address type. Subnets need <b>remote_prefix_length</b>; ike_group needs <b>remote_ike_group</b>. </td>
        </tr>
        <tr>
            <td>  </td>
            <td><b> local_port </b></td>
            <td> false </td>
            <td> 0 </td>
            <td>  </td>
            <td> Local port range start. 0 means any port. </td>
        </tr>
        <tr>
            <td>  </td>
            <td><b> local_end_port </b></td>
            <td> false </td>
            <td> 65535 </td>
            <td>  </td>
            <td> Local port range end. </td>
        </tr>
        <tr>
            <td>  </td>
            <td><b> local_protocol </b></td>
            <td> false </td>
            <td> 0 </td>
            <td>  </td>
            <td> Local IP protocol number. 0 means any protocol. Refer to IANA Protocol Numbers. </td>
        </tr>
        <tr>
            <td>  </td>
            <td><b> remote_port </b></td>
            <td> false </td>
            <td> 0 </td>
            <td>  </td>
            <td> Remote port range start. 0 means any port. </td>
        </tr>
        <tr>
            <td>  </td>
            <td><b> remote_end_port </b></td>
            <td> false </td>
            <td> 65535 </td>
            <td>  </td>
            <td> Remote port range end. </td>
        </tr>
        <tr>
            <td>  </td>
            <td><b> remote_protocol </b></td>
            <td> false </td>
            <td> 0 </td>
            <td>  </td>
            <td> Remote IP protocol number. 0 means any protocol. </td>
        </tr>
        <tr>
            <td>  </td>
            <td><b> auto_start </b></td>
            <td> false </td>
            <td>  </td>
            <td> Yes, No </td>
            <td> If set to <i>Yes</i>, the IPSec tunnel starts automatically. </td>
        </tr>
        <tr>
            <td>  </td>
            <td><b> on_demand </b></td>
            <td> false </td>
            <td>  </td>
            <td> Yes, No </td>
            <td> If set to <i>Yes</i>, the IPSec tunnel is triggered on demand by matching traffic. </td>
        </tr>
        <tr>
            <td>  </td>
            <td><b> ipsec_key_overlap </b></td>
            <td> false </td>
            <td> 5 </td>
            <td>  </td>
            <td> Phase 2 SA rekey threshold as a percentage of key lifetime. Range: 1–90. </td>
        </tr>
        <tr>
            <td>  </td>
            <td><b> proposal_protocol </b></td>
            <td> false </td>
            <td> esp </td>
            <td>
                esp,
                ah,
                ah_esp
            </td>
            <td> Security protocol to use in the proposal. <i>ah_esp</i> enables both simultaneously. </td>
        </tr>
        <tr>
            <td>  </td>
            <td><b> esp_encryption </b></td>
            <td> false </td>
            <td> ESP_AES128_GCM_16 </td>
            <td>
                ESP_DES,
                ESP_3DES,
                ESP_NULL,
                ESP_AES_128,
                ESP_AES_192,
                ESP_AES_256,
                ESP_AES128_GCM_16,
                ESP_AES192_GCM_16,
                ESP_AES256_GCM_16,
                ESP_AES128_GMAC,
                ESP_AES192_GMAC,
                ESP_AES256_GMAC
            </td>
            <td> ESP encryption algorithm. </td>
        </tr>
        <tr>
            <td>  </td>
            <td><b> esp_authentication </b></td>
            <td> false </td>
            <td> NONE </td>
            <td>
                HMAC-MD5,
                HMAC-SHA,
                CMAC-AES-XCBC,
                HMAC-SHA2-512,
                NONE
            </td>
            <td>
                ESP authentication algorithm.
                Must be <i>NONE</i> when using GCM or GMAC encryption.
            </td>
        </tr>
        <tr>
            <td>  </td>
            <td><b> ah_authentication </b></td>
            <td> false </td>
            <td> AH_MD5 </td>
            <td>
                AH_MD5,
                AH_SHA,
                AH_AES_XCBC,
                AH_AES_128_GMAC,
                AH_AES_192_GMAC,
                AH_AES_256_GMAC,
                AH_SHA2_512
            </td>
            <td>
                AH authentication algorithm.
                Used when <b>proposal_protocol</b> is <i>ah</i> or <i>ah_esp</i>.
            </td>
        </tr>
        <tr>
            <td>  </td>
            <td><b> encapsulation_mode </b></td>
            <td> false </td>
            <td> Tunnel </td>
            <td>
                Transport,
                Tunnel
            </td>
            <td>
                IPSec encapsulation mode. Default is <i>Tunnel</i> (adds a new IP
                header — required for site-to-site VPNs and subnet routing).
                Set to <i>Transport</i> only for direct host-to-host tunnels where
                the original IP header must be preserved. Using <i>Transport</i>
                for site-to-site scenarios will cause routed traffic to be dropped.
            </td>
        </tr>
        <tr>
            <td>  </td>
            <td><b> extended_seq_num </b></td>
            <td> false </td>
            <td> 0 </td>
            <td> 0, 1 </td>
            <td> Enables Extended Sequence Numbers. 0 = disabled, 1 = enabled. </td>
        </tr>
        <tr>
            <td>  </td>
            <td><b> key_refresh_minutes </b></td>
            <td> false </td>
            <td> 60 </td>
            <td>  </td>
            <td> Phase 2 SA timer-based rekey interval in minutes. Applies to both ESP and AH. </td>
        </tr>
        <tr>
            <td>  </td>
            <td><b> key_refresh_kb </b></td>
            <td> false </td>
            <td> not set </td>
            <td>  </td>
            <td>
                Phase 2 SA traffic-based rekey threshold in KB. 0 = disabled.
                Applies to both ESP and AH. Set <b>ipsec_flags_use_life_size</b> to
                <i>Yes</i> for this value to take effect.
            </td>
        </tr>
        <tr>
            <td>  </td>
            <td><b> ipsec_role </b></td>
            <td> false </td>
            <td> not set </td>
            <td>
                Initiator,
                Responder,
                Both,
                Neither
            </td>
            <td> Phase 2 SA connection role for this data tunnel. </td>
        </tr>
        <tr>
            <td>  </td>
            <td><b> ipsec_initiator_dh_group </b></td>
            <td> false </td>
            <td>  </td>
            <td> 0, 1, 2, 5, 14, 19, 20, 21, 24 </td>
            <td>
                Enables PFS (Perfect Forward Secrecy) for Phase 2 SA when this host
                is the initiator. <i>0</i> = PFS disabled (default). Any non-zero
                value enables PFS with that DH group.
            </td>
        </tr>
        <tr>
            <td>  </td>
            <td><b> ipsec_responder_dh_group </b></td>
            <td> false </td>
            <td>  </td>
            <td>
                NO_PFS,
                GROUP_1,
                GROUP_2,
                GROUP_5,
                GROUP_14,
                GROUP_19,
                GROUP_20,
                GROUP_21,
                GROUP_24
            </td>
            <td>
                DH group(s) accepted when this host is the PFS responder. Multiple
                values may be space-separated (e.g. <i>NO_PFS GROUP_2 GROUP_14</i>).
                Omit to leave PFS responder behaviour at AIX defaults.
            </td>
        </tr>
        <tr>
            <td>  </td>
            <td><b> ipsec_flags_use_life_size </b></td>
            <td> false </td>
            <td> not set </td>
            <td> Yes, No </td>
            <td>
                Enables traffic-based rekeying at the protection level.
                Must be set to <i>Yes</i> when <b>key_refresh_kb</b> is non-zero,
                otherwise the KB limit is written to the XML but silently ignored
                by AIX.
            </td>
        </tr>
        <tr>
            <td>  </td>
            <td><b> ipsec_flags_use_commit_bit </b></td>
            <td> false </td>
            <td> not set </td>
            <td> Yes, No </td>
            <td>
                IKEv1 commit bit. Always set to <i>No</i> for IKEv2 tunnels.
            </td>
        </tr>
        <tr>
            <td>  </td>
            <td><b> local_prefix_length </b></td>
            <td> true* </td>
            <td>  </td>
            <td>  </td>
            <td>
                Prefix length of <b>local_ip</b>. Required when <b>local_id_type</b> is a subnet.
            </td>
        </tr>
        <tr>
            <td>  </td>
            <td><b> remote_prefix_length </b></td>
            <td> true* </td>
            <td>  </td>
            <td>  </td>
            <td>
                Prefix length of <b>remote_ip</b>. Required when <b>remote_id_type</b> is a subnet.
            </td>
        </tr>
        <tr>
            <td>  </td>
            <td><b> remote_ike_group </b></td>
            <td> true* </td>
            <td>  </td>
            <td>  </td>
            <td>
                Name of an entry in <b>ipsec_ike_groups</b>. Required when <b>remote_id_type</b> is <i>ike_group</i>.
            </td>
        </tr>
        <tr>
            <td>  </td>
            <td><b> ipsec_responder_key_refresh_max_minutes </b></td>
            <td> false </td>
            <td> not set </td>
            <td>  </td>
            <td>
                Longest phase 2 key lifetime accepted as responder, in minutes.
            </td>
        </tr>
        <tr>
            <td>  </td>
            <td><b> ipsec_responder_key_refresh_min_minutes </b></td>
            <td> false </td>
            <td> not set </td>
            <td>  </td>
            <td>
                Shortest phase 2 key lifetime accepted as responder, in minutes.
            </td>
        </tr>
        <tr>
            <td>  </td>
            <td><b> ipsec_responder_key_refresh_max_kb </b></td>
            <td> false </td>
            <td> not set </td>
            <td>  </td>
            <td>
                Largest phase 2 key lifetime accepted as responder, in KB.
            </td>
        </tr>
        <tr>
            <td>  </td>
            <td><b> ipsec_responder_key_refresh_min_kb </b></td>
            <td> false </td>
            <td> not set </td>
            <td>  </td>
            <td>
                Smallest phase 2 key lifetime accepted as responder, in KB.
            </td>
        </tr>
        <tr>
            <td><b> ipsec_ike_groups </b></td>
            <td>  </td>
            <td> false </td>
            <td> [] </td>
            <td>  </td>
            <td>
                List of IKEGroup definitions, so one policy can serve several peers. Each entry has <b>name</b> and <b>ids</b>. Each id has <b>type</b> (a <b>local_id_type</b> value, <i>ipv4_range</i> or <i>ipv6_range</i>), <b>value</b>, <b>prefix_length</b> for a subnet, <b>value_to</b> for a range, and optionally <b>ip</b>, <b>protocol</b> and <b>port</b>.
            </td>
        </tr>
        <tr>
            <td><b> ipsec_proposals </b></td>
            <td>  </td>
            <td> false </td>
            <td> [] </td>
            <td>  </td>
            <td>
                List of IPSecProposal definitions, for several protocols in one proposal or different settings for AH and ESP. Each entry has <b>name</b> and <b>protocols</b>. Each protocol has <b>protocol</b> (<i>esp</i> or <i>ah</i>) and the matching keys: <b>esp_encryption</b>, <b>esp_authentication</b>, <b>ah_authentication</b>, <b>encapsulation_mode</b>, <b>extended_seq_num</b>, <b>key_refresh_minutes</b>, <b>key_refresh_kb</b>. A data tunnel using one of these must not set those keys itself.
            </td>
        </tr>
        <tr>
            <td><b> ipsec_ike_service_group </b></td>
            <td>  </td>
            <td> false </td>
            <td> ike </td>
            <td>  </td>
            <td> 
                IKE service group name.
            </td>
        </tr>
        <tr>
            <td><b> ipsec_ike_start_wait </b></td>
            <td>  </td>
            <td> false </td>
            <td> 5 </td>
            <td>  </td>
            <td> 
                Wait time after starting IKE service (seconds)
            </td>
        </tr>
        <tr>
            <td><b> ipsec_ike_activate_wait </b></td>
            <td>  </td>
            <td> false </td>
            <td> 5 </td>
            <td>  </td>
            <td> 
                Wait time after activating tunnel (seconds).
            </td>
        </tr>
    </tbody>
</table>

**NOTES**:
- ***ipsec_action*** needs to be set to "up", when you want to create an ipsec tunnel on a system.
- ***ipsec_action*** needs to be set to "down", when you want to tear down an ipsec tunnel on a system.
- ***ipsec_action*** needs to be set to "status", when you want to check the status of ipsec tunnel(s) in a system.
- You need to set the ***ipsec_ike_start_wait*** and ***ipsec_ike_activate_wait*** values based on your environment, the default is set to 5 seconds.
- ***preshared_key_format*** defaults to `ASCII`. If your key value is a raw hex string, you must explicitly set `preshared_key_format: Hex`. Omitting this when supplying a hex key causes `ikedb` to misinterpret it as ASCII, resulting in silent IKE authentication failure.
- ***encapsulation_mode*** defaults to `Tunnel`. Set it to `Transport` only for direct host-to-host tunnels. Using `Transport` for site-to-site (subnet routing) scenarios will silently drop traffic.
- ***ike_prf*** defaults to `NONE` (AIX uses the integrity hash algorithm as the PRF). Set it explicitly only when your peer mandates a specific PRF. Do not mix algorithm families (e.g. `AES_XCBC` hash with `PRF_HMAC_MD5`).
- ***ike_xcng_mode*** `Main` and `Aggressive` apply to IKEv1 only. With ***ike_version*** `2` the role accepts only `None`, or leaving it out.
- Optional attributes shown with default "not set" are left out of the generated XML unless you set them, matching the AIX reference configurations; `ikedb` then applies its own default. `AH_KeyRefreshKB` is always written (default `0`), `ESP_KeyRefreshKB` only when ***key_refresh_kb*** is set.
- Tunnel, protection, proposal and group names are XML IDs: they must all differ from each other, even across types, must start with a letter, `_` or `:`, and can only contain letters, digits and `.`, `_`, `:`, `-`.
- With `ipsec_generate_config: true`, the role checks values against the AIX_VPN DTD (`ikedb -o`) before writing the file. Quote `"Yes"` and `"No"`: unquoted, YAML turns them into booleans and the role rejects them.
- Tunnels that share a ***protection_ref*** (IKE or data) or ***proposal_ref*** produce a single XML block built from the first tunnel that uses it. Later tunnels may omit those settings, but any they set must match the first tunnel, otherwise the role fails instead of silently ignoring them.
- When the config file's directory does not exist, the role creates it as `root:system` with mode `0700`. An existing directory is left untouched.
- Preshared keys are never printed in task output, and the generated file is excluded from `--diff` output.

## Dependencies

None

## Example Playbook

### Generate config and bring up tunnel (recommended)

```yaml
- name: Generate IPsec config and bring up tunnel
  hosts: machine_a
  gather_facts: false
  vars:
    ipsec_action: "up"
    ipsec_generate_config: true
    ipsec_config_file: "/etc/ipsec/tunnel_config.xml"
    ipsec_ike_service_group: "ike"
    ipsec_ike_start_wait: 5
    ipsec_ike_activate_wait: 5

    ipsec_ike_tunnels:
      - name: "Key_Tunnel"
        protection_ref: "ike_aes256"
        local_ip: "10.0.0.1"
        remote_ip: "10.0.0.2"
        auth_method: "Preshared_key"
        preshared_key: "MyS3cur3Passphrase!"  # ASCII passphrase (default format)
        # preshared_key: "3132333435363738"   # Hex string — set preshared_key_format: Hex
        # preshared_key_format: "Hex"         # Uncomment if supplying a hex-encoded key
        ike_version: "2"   # Override default (1) — IKEv2 recommended for new deployments
        ike_role: "Both"

    ipsec_data_tunnels:
      - name: "Data_Tunnel"
        ike_tunnel_ref: "Key_Tunnel"
        protection_ref: "IPsec_protect"
        proposal_ref: "IPsec_proposal"
        local_ip: "10.0.0.1"
        remote_ip: "10.0.0.2"
        auto_start: "No"
        on_demand: "Yes"

  tasks:
    - name: Bring up IPsec tunnel
      ansible.builtin.include_role:
        name: ibm.power_aix.ipsec
```

### Bring up tunnel with a pre-built XML file

```yaml
- name: Bring up IPsec tunnel (pre-built XML)
  hosts: machine_a, machine_b
  gather_facts: false
  vars:
    ipsec_action: "up"
    ipsec_generate_config: false
    ipsec_config_file: "/etc/ipsec/tunnel_config.xml"
    ipsec_ike_service_group: "ike"
    ipsec_ike_start_wait: 5
    ipsec_ike_activate_wait: 5

  tasks:
    - name: Bring up IPsec tunnel
      ansible.builtin.include_role:
        name: ibm.power_aix.ipsec
```

### Tear down tunnel

```yaml
- name: Tear down IPsec tunnel
  hosts: machine_a, machine_b
  gather_facts: false
  vars:
    ipsec_action: "down"
    ipsec_ike_service_group: "ike"

  tasks:
    - name: Tear down IPsec tunnel
      ansible.builtin.include_role:
        name: ibm.power_aix.ipsec
```

### Check tunnel status

```yaml
- name: Verify IPsec tunnel status
  hosts: machine_a, machine_b
  gather_facts: false
  vars:
    ipsec_action: "status"

  tasks:
    - name: Check IPsec tunnel status
      ansible.builtin.include_role:
        name: ibm.power_aix.ipsec
```
## Copyright
© Copyright IBM Corporation 2022