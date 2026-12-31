# Endpoint check. Envoy asks for data.envoy.authz.decision on every request.
package envoy.authz

default decision := {"allowed": false, "http_status": 403}

# No token, a bad signature, or an expired token.
decision := {"allowed": false, "http_status": 401} if not claims

# Allowed: hand the service what it needs, so it never reads the token itself.
decision := {
	"allowed": true,
	"headers": {
		"x-user-id": claims.sub,
		"x-employer-id": employer,
		"x-visible-fields": concat(",", visible_fields),
		"authorization": req.headers.authorization,
	},
} if {
	allow
}

allow if {
	is_string(employer)
	some role in claims.roles
	some rule in data.roles[role].access
	req.method in rule.methods
	glob.match(rule.path, ["/"], path)
}

visible_fields contains field if {
	some role in claims.roles
	some field in data.roles[role].fields
}

# Live data, delivered by OPAL from the users service.
employer := data.user_employers[claims.sub]

req := input.attributes.request.http

path := concat("/", input.parsed_path)

# OPA verifies the token itself: Istio runs this check before its own JWT check.
claims := payload if {
	startswith(req.headers.authorization, "Bearer ")
	token := substring(req.headers.authorization, 7, -1)
	[valid, _, payload] := io.jwt.decode_verify(token, {
		"cert": json.marshal(data.jwks),
		"iss": "opal-lab",
		"aud": "orders",
	})
	valid
}
