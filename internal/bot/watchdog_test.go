package bot

import (
	"testing"
	"time"
)

func TestWatchDogQuiet(t *testing.T) {
	for _, c := range []struct {
		at   string
		want bool
	}{
		{"2026-11-30T21:59:00Z", false}, // winter: 16:59 New York
		{"2026-11-30T22:00:00Z", true},
		{"2026-11-30T23:05:00Z", true}, // 02:05 EAT entry candle
		{"2026-11-30T23:29:59Z", true},
		{"2026-11-30T23:30:00Z", false},
		{"2026-07-07T20:59:00Z", false}, // summer: 16:59 New York
		{"2026-07-07T21:00:00Z", true},
		{"2026-07-07T22:29:00Z", true},
		{"2026-07-07T22:30:00Z", false},
		{"2026-12-01T12:00:00Z", false},
		{"2026-11-28T12:00:00Z", true},  // Saturday
		{"2026-11-29T21:00:00Z", true},  // Sunday before the open
		{"2026-11-29T23:05:00Z", true},  // Sunday first candle
		{"2026-11-29T23:40:00Z", false}, // Sunday, trading
		{"2026-11-27T20:30:00Z", false}, // Friday, trading
		{"2026-11-27T21:30:00Z", true},  // Friday close
	} {
		at, err := time.Parse(time.RFC3339, c.at)
		if err != nil {
			t.Fatal(err)
		}
		if got := watchDogQuiet(at); got != c.want {
			t.Errorf("%s: got %v, want %v", c.at, got, c.want)
		}
	}
}
