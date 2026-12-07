package clean

import (
	"errors"
	"strconv"
	"testing"
)

func TestParsePort(t *testing.T) {
	tests := []struct {
		name    string
		in      string
		want    uint16
		wantErr error
	}{
		{"valid", "8080", 8080, nil},
		{"trimmed", "  443\n", 443, nil},
		{"lower bound", "1", 1, nil},
		{"upper bound", "65535", 65535, nil},
		{"empty", "", 0, ErrEmpty},
		{"blank", "   ", 0, ErrEmpty},
		{"not a number", "http", 0, strconv.ErrSyntax},
		{"negative", "-1", 0, strconv.ErrSyntax},
		{"zero", "0", 0, ErrOutOfRange},
		{"overflow", "65536", 0, ErrOutOfRange},
		{"huge", "99999999999999999999", 0, ErrOutOfRange},
	}

	for _, tt := range tests {
		t.Run(tt.name, func(t *testing.T) {
			got, err := ParsePort(tt.in)
			if !errors.Is(err, tt.wantErr) {
				t.Fatalf("ParsePort(%q) error = %v, want %v", tt.in, err, tt.wantErr)
			}
			if got != tt.want {
				t.Fatalf("ParsePort(%q) = %d, want %d", tt.in, got, tt.want)
			}
		})
	}
}
