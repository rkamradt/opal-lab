package envoy.authz_test

import data.envoy.authz

roles := {"viewer": {
	"access": [{"methods": ["GET"], "path": "orders/*"}],
	"fields": ["id"],
}}

request(method) := {"parsed_path": ["orders", "1"], "attributes": {"request": {"http": {"method": method, "headers": {}}}}}

decide(method, user) := result if {
	result := authz.decision with input as request(method)
		with data.roles as roles
		with data.user_employers as {"bob": "acme"}
		with authz.claims as {"sub": user, "roles": ["viewer"]}
}

test_viewer_can_read if decide("GET", "bob").allowed

test_viewer_cannot_delete if not decide("DELETE", "bob").allowed

test_user_without_employer_is_denied if not decide("GET", "dave").allowed

test_no_token_is_401 if {
	result := authz.decision with input as request("GET")
	result.http_status == 401
}
