// Package clean is a small module that must pass every Go CI gate.
package clean

import (
	"errors"
	"fmt"
	"strconv"
	"strings"
)

// ErrEmpty reports that the input holds no digits.
var ErrEmpty = errors.New("empty input")

// ErrOutOfRange reports a port outside 1 to 65535.
var ErrOutOfRange = errors.New("port out of range")

// ParsePort converts text to a TCP port number.
// It trims surrounding white space and rejects 0 and values above 65535.
func ParsePort(s string) (uint16, error) {
	s = strings.TrimSpace(s)
	if s == "" {
		return 0, ErrEmpty
	}

	n, err := strconv.ParseUint(s, 10, 16)
	if err != nil {
		if errors.Is(err, strconv.ErrRange) {
			return 0, fmt.Errorf("%w: %q", ErrOutOfRange, s)
		}
		return 0, fmt.Errorf("parse port %q: %w", s, err)
	}
	if n == 0 {
		return 0, fmt.Errorf("%w: %q", ErrOutOfRange, s)
	}

	return uint16(n), nil
}
