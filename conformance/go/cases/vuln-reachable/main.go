// Package main calls a function with a known vulnerability, on purpose.
// Do not copy this code into production.
package main

import (
	"fmt"

	"golang.org/x/text/language"
)

func main() {
	tags, _, err := language.ParseAcceptLanguage("en-US,fr;q=0.8")
	fmt.Println(tags, err)
}
