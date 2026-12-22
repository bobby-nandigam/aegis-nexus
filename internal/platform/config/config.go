// Package config loads AEGIS Nexus service configuration from the environment.
// Secrets are read only from the environment, never from source or committed files.
package config

import (
	"fmt"
	"os"
)

type Config struct {
	DatabaseURL  string
	ServiceToken string // internal service-to-service auth (X-Service-Token)
	HTTPAddr     string
}

// Load reads configuration from the environment, applying safe local defaults
// for non-secret values. DatabaseURL is required.
func Load() (Config, error) {
	c := Config{
		DatabaseURL:  os.Getenv("DATABASE_URL"),
		ServiceToken: os.Getenv("SERVICE_TOKEN"),
		HTTPAddr:     getenv("HTTP_ADDR", ":8080"),
	}
	if c.DatabaseURL == "" {
		return Config{}, fmt.Errorf("DATABASE_URL is required")
	}
	return c, nil
}

func getenv(k, def string) string {
	if v := os.Getenv(k); v != "" {
		return v
	}
	return def
}
