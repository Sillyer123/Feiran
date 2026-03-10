package proxy

import (
	"io"
	"log"
	"net/http"
	"net/http/httputil"
	"net/url"
	"time"
)

func NewReverseProxy(upstream string, timeout time.Duration) (*httputil.ReverseProxy, error) {
	target, err := url.Parse(upstream)
	if err != nil {
		return nil, err
	}

	proxy := httputil.NewSingleHostReverseProxy(target)

	originalDirector := proxy.Director
	proxy.Director = func(req *http.Request) {
		originalDirector(req)
		req.Host = target.Host
	}

	proxy.Transport = &http.Transport{
		Proxy: http.ProxyFromEnvironment,
	}

	proxy.ModifyResponse = func(resp *http.Response) error {
		return nil
	}

	proxy.ErrorHandler = func(w http.ResponseWriter, r *http.Request, err error) {
		log.Printf("proxy error: %v", err)
		w.WriteHeader(http.StatusBadGateway)
		_, _ = w.Write([]byte("upstream error"))
	}

	return proxy, nil
}

// ReadAndRewriteBody reads the request body and allows modification before forwarding.
func ReadAndRewriteBody(r *http.Request, rewrite func([]byte) ([]byte, error)) error {
	if r.Body == nil {
		return nil
	}

	bodyBytes, err := io.ReadAll(r.Body)
	if err != nil {
		return err
	}

	_ = r.Body.Close()

	newBody, err := rewrite(bodyBytes)
	if err != nil {
		return err
	}

	r.Body = io.NopCloser(io.Reader(io.NewSectionReader(
		io.NewBuffer(newBody), 0, int64(len(newBody)),
	)))

	r.ContentLength = int64(len(newBody))

	return nil
}
