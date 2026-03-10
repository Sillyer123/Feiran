package config

import (
	"os"
	"time"
)

type Config struct {
	ListenAddr   string
	UpstreamURL  string
	RequestTimeout time.Duration
}

func Load() *Config {
	listen := getEnv("LISTEN_ADDR", ":8080")
	upstream := getEnv("UPSTREAM_URL", "http://localhost:9000")
	timeoutStr := getEnv("REQUEST_TIMEOUT_SECONDS", "30")

	timeoutSec, _ := time.ParseDuration(timeoutStr + "s")

	return &Config{
		ListenAddr: listen,
		UpstreamURL: upstream,
		RequestTimeout: timeoutSec,
	}
}

func getEnv(key, fallback string) string {
	if val, ok := os.LookupEnv(key); ok {
		return val
	}
	return fallback
}
