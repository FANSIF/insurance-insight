// Download only the published ICBC and CCB endpoints, using Go's default
// certificate and host verification. Never follow a redirect off the API.
package main

import (
	"io"
	"log"
	"net/http"
	"os"
	"regexp"
	"time"
)

func main() {
	if len(os.Args) != 2 || (!regexp.MustCompile(`^https://papi\.icbc\.com\.cn/interestRate/deposit/queryRMBDeposit(DateList\?type=CH|Info\?type=CH&date=[0-9]{4}-[0-9]{2}-[0-9]{2})$`).MatchString(os.Args[1]) && !regexp.MustCompile(`^https://www\.ccb\.com/chn/2025-(09|10|11)/[0-9]{2}/article_[0-9]+\.shtml$`).MatchString(os.Args[1])) {
		log.Fatal("unexpected bank URL")
	}
	client := http.Client{Timeout: 25 * time.Second, CheckRedirect: func(*http.Request, []*http.Request) error { return http.ErrUseLastResponse }}
	resp, err := client.Get(os.Args[1])
	if err != nil {
		log.Fatal(err)
	}
	defer resp.Body.Close()
	if resp.StatusCode != 200 {
		log.Fatal(resp.Status)
	}
	if _, err = io.Copy(os.Stdout, io.LimitReader(resp.Body, 1048576)); err != nil {
		log.Fatal(err)
	}
}
