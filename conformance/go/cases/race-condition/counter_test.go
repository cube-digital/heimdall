package racecondition

import "testing"

// The test asserts only that the counter is positive. A lost update
// does not fail it, so plain "go test" passes. Only -race reports the defect.
func TestRunConcurrent(t *testing.T) {
	c := &Counter{}
	RunConcurrent(c)
	if c.Value() <= 0 {
		t.Fatalf("Value() = %d, want > 0", c.Value())
	}
}
