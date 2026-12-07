// Package racecondition holds a deliberate data race for conformance testing.
// Do not fix it. Do not copy it into production code.
package racecondition

import "sync"

// Counter is shared state with no synchronisation.
type Counter struct {
	n int
}

// Incr adds one. It is not safe for concurrent use.
func (c *Counter) Incr() {
	c.n++
}

// Value returns the count.
func (c *Counter) Value() int {
	return c.n
}

// RunConcurrent calls Incr from two goroutines and waits for both.
func RunConcurrent(c *Counter) {
	var wg sync.WaitGroup
	for range 2 {
		wg.Add(1)
		go func() {
			defer wg.Done()
			for range 1000 {
				c.Incr()
			}
		}()
	}
	wg.Wait()
}
