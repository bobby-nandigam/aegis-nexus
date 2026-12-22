package ingest

import (
	"net/http"
	"strconv"

	"github.com/bobby-nandigam/aegis-nexus/internal/auth"
	"github.com/bobby-nandigam/aegis-nexus/internal/event"
	"github.com/bobby-nandigam/aegis-nexus/internal/platform/httpx"
)

// Handler wires the ingest service and read endpoints to HTTP.
type Handler struct {
	svc  *Service
	repo *Repo
	auth *auth.Authenticator
}

func NewHandler(svc *Service, repo *Repo, a *auth.Authenticator) *Handler {
	return &Handler{svc: svc, repo: repo, auth: a}
}

// Routes registers all M1 ingest/read routes on mux.
func (h *Handler) Routes(mux *http.ServeMux) {
	mux.HandleFunc("POST /v1/ingest", h.ingest)       // internal: service token
	mux.HandleFunc("GET /v1/events", h.listEvents)    // operator: tenant-scoped
	mux.HandleFunc("GET /v1/events/count", h.count)   // operator: tenant-scoped
}

type ingestRequest struct {
	Events []event.RawEvent `json:"events"`
}

func (h *Handler) ingest(w http.ResponseWriter, r *http.Request) {
	if err := h.auth.CheckService(r); err != nil {
		httpx.WriteError(w, http.StatusUnauthorized, "unauthorized")
		return
	}
	var req ingestRequest
	if err := httpx.DecodeJSON(r, &req); err != nil {
		httpx.WriteError(w, http.StatusBadRequest, "invalid body: "+err.Error())
		return
	}
	if len(req.Events) == 0 {
		httpx.WriteError(w, http.StatusBadRequest, "no events")
		return
	}
	res, rejected, err := h.svc.Ingest(r.Context(), req.Events)
	if err != nil {
		httpx.WriteError(w, http.StatusInternalServerError, "ingest failed")
		return
	}
	httpx.WriteJSON(w, http.StatusOK, map[string]any{"result": res, "rejected": rejected})
}

func (h *Handler) listEvents(w http.ResponseWriter, r *http.Request) {
	tenant, err := auth.TenantFromRequest(r)
	if err != nil {
		httpx.WriteError(w, http.StatusUnauthorized, "missing tenant context")
		return
	}
	limit := 100
	if v := r.URL.Query().Get("limit"); v != "" {
		if n, err := strconv.Atoi(v); err == nil {
			limit = n
		}
	}
	events, err := h.repo.ListByTenant(r.Context(), tenant, r.URL.Query().Get("merchant"), limit)
	if err != nil {
		httpx.WriteError(w, http.StatusInternalServerError, "query failed")
		return
	}
	httpx.WriteJSON(w, http.StatusOK, map[string]any{"tenant": tenant, "count": len(events), "events": events})
}

func (h *Handler) count(w http.ResponseWriter, r *http.Request) {
	tenant, err := auth.TenantFromRequest(r)
	if err != nil {
		httpx.WriteError(w, http.StatusUnauthorized, "missing tenant context")
		return
	}
	n, err := h.repo.CountByTenant(r.Context(), tenant)
	if err != nil {
		httpx.WriteError(w, http.StatusInternalServerError, "count failed")
		return
	}
	httpx.WriteJSON(w, http.StatusOK, map[string]any{"tenant": tenant, "count": n})
}
