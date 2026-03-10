package main

import (
	"log"
	"net/http"
	"time"

	"llm-desensitize-proxy/internal/config"
	"llm-desensitize-proxy/internal/proxy"
)

func main() {
	cfg := config.Load()

	reverseProxy, err := proxy.NewReverseProxy(cfg.UpstreamURL, cfg.RequestTimeout)
	if err != nil {
		log.Fatalf("failed to create proxy: %v", err)
	}

	handler := http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
		start := time.Now()

		err := proxy.ReadAndRewriteBody(r, func(body []byte) ([]byte, error) {
			// placeholder for future desensitization logic
			return body, nil
		})
		if err != nil {
			log.Printf("body rewrite error: %v", err)
			w.WriteHeader(http.StatusBadRequest)
			return
		}

		reverseProxy.ServeHTTP(w, r)

		log.Printf("request processed in %v", time.Since(start))
	})

	http.Handle("/", handler)

	log.Printf("listening on %s, proxying to %s", cfg.ListenAddr, cfg.UpstreamURL)
	if err := http.ListenAndServe(cfg.ListenAddr, nil); err != nil {
		log.Fatalf("server failed: %v", err)
	}
}
