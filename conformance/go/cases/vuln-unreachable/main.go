// Package main imports a vulnerable module but never calls the vulnerable
// function. It is the negative control for the reachability analysis.
package main

import (
	"fmt"

	"golang.org/x/text/language"
)

func main() {
	fmt.Println(language.English)
}
