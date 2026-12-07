package main

import "os"

func main() {
	f, _ := os.Open("missing.txt")
	f.Close()
}
