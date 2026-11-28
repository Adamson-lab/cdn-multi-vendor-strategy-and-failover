package main

import (
	"fmt"
	"os"
	"strconv"
)

func decideFailover(weight int, threshold int, autoFailover bool) string {
	if !autoFailover {
		return "MANUAL_HOLD"
	}
	if weight <= 0 || threshold <= 2 {
		return "SHIFT_TO_STANDBY"
	}
	return "HOLD_ACTIVE_WEIGHT"
}

func main() {
	weight := 70
	threshold := 3
	if len(os.Args) > 1 {
		if v, err := strconv.Atoi(os.Args[1]); err == nil {
			weight = v
		}
	}
	if len(os.Args) > 2 {
		if v, err := strconv.Atoi(os.Args[2]); err == nil {
			threshold = v
		}
	}
	fmt.Printf("go_steer weight=%d threshold=%d decision=%s\n", weight, threshold, decideFailover(weight, threshold, true))
}
