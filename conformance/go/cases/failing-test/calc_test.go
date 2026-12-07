package calc

import "testing"

// TestAdd is deliberately false: 2+2 is 4, not 5. The conformance suite
// expects this test to fail.
func TestAdd(t *testing.T) {
	if got := Add(2, 2); got != 5 {
		t.Errorf("Add(2, 2) = %d, want 5", got)
	}
}
