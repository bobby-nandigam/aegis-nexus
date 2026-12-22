// Package auth provides the deterministic access controls for M1: a
// constant-time service-token check for internal endpoints (ingest, replay) and
// tenant-context extraction for operator read endpoints.
//
// This is the deterministic safety layer — it never depends on any learned
// model. Tenant scoping here is what makes cross-tenant reads impossible at the
// handler boundary; the repository additionally refuses any query without a
// tenant filter (defense in depth). See docs/security/TENANT_ISOLATION.md.
package auth

import (
	"crypto/subtle"
	"errors"
	"net/http"
	"strings"
)

var (
	ErrNoServiceToken  = errors.New("missing or invalid service token")
	ErrNoTenantContext = errors.New("missing tenant context")
)

// Authenticator holds the configured secrets.
type Authenticator struct {
	serviceToken string
}

func New(serviceToken string) *Authenticator { return &Authenticator{serviceToken: serviceToken} }

// CheckService verifies the X-Service-Token header in constant time. If no
// service token is configured, internal endpoints are refused (fail closed).
func (a *Authenticator) CheckService(r *http.Request) error {
	if a.serviceToken == "" {
		return ErrNoServiceToken
	}
	got := r.Header.Get("X-Service-Token")
	if got == "" || subtle.ConstantTimeCompare([]byte(got), []byte(a.serviceToken)) != 1 {
		return ErrNoServiceToken
	}
	return nil
}

// TenantFromRequest extracts the authenticated tenant for operator reads.
//
// M1 uses an explicit X-Tenant-ID header as the tenant context; M-later replaces
// this with a verified JWT claim (the extraction point stays the same). The key
// property enforced now is that EVERY read carries a tenant and the repository
// scopes to it — no endpoint returns cross-tenant rows.
func TenantFromRequest(r *http.Request) (string, error) {
	t := strings.TrimSpace(r.Header.Get("X-Tenant-ID"))
	if t == "" {
		return "", ErrNoTenantContext
	}
	return t, nil
}
