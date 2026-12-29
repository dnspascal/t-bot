package main

import (
	"fmt"
	"os"
	"path/filepath"
	"slices"
	"strings"
	"time"
)

// dailyMarkets is the pre-registered list in research/studies/2026-12-29-daily-trend-portfolio.
var dailyMarkets = []string{"XAUUSD", "XAGUSD", "SpotCrude", "SpotBrent", "NatGas", "US500", "NAS100", "US30", "GER40",
	"UK100", "JPN225", "EURUSD", "GBPUSD", "USDJPY", "AUDUSD", "USDCAD", "USDCHF", "NZDUSD"}

// brokerSymbols lists every symbol the account can see and saves the names to logs/symbols_<date>.txt.
func brokerSymbols(root string) (map[string]int64, error) {
	c, err := connect()
	if err != nil {
		return nil, err
	}
	defer c.Close()
	syms, err := c.ListSymbols()
	if err != nil {
		return nil, err
	}
	ids := map[string]int64{}
	var lines []string
	for _, s := range syms {
		ids[strings.ToUpper(s.SymbolName)] = s.SymbolID
		lines = append(lines, fmt.Sprintf("%s=%d", s.SymbolName, s.SymbolID))
	}
	slices.Sort(lines)
	path := filepath.Join(root, "logs", "symbols_"+time.Now().Format(time.DateOnly)+".txt")
	if err := os.WriteFile(path, []byte(strings.Join(lines, "\n")+"\n"), 0o644); err != nil {
		return nil, err
	}
	fmt.Println("broker symbol list:", path)
	return ids, nil
}

// dailyJobs adds a D1-only download from 2010 for each market found; names not found are printed and skipped.
func dailyJobs(root string, names []string, funcs map[string]func(string, *progress) error) ([]string, error) {
	if len(names) == 0 {
		names = dailyMarkets
	}
	ids, err := brokerSymbols(root)
	if err != nil {
		return nil, err
	}
	var order, missing []string
	for _, n := range names {
		id, ok := ids[strings.ToUpper(n)]
		if !ok {
			missing = append(missing, n)
			continue
		}
		j := job{key: "d1_" + n, symbol: n, id: id, from: day("2010-01-01"), label: "d1", tfs: []string{"D1"}}
		funcs[j.key] = func(root string, p *progress) error { return downloadSymbol(root, j, p) }
		order = append(order, j.key)
	}
	if len(missing) > 0 {
		fmt.Println("not found (check the symbol list):", strings.Join(missing, ", "))
	}
	if len(order) == 0 {
		return nil, fmt.Errorf("no markets found")
	}
	return order, nil
}

// dailySpecs prints contract details and samples spreads for the daily markets (or the names given).
func dailySpecs(root string, names []string, sample time.Duration) error {
	if len(names) == 0 {
		names = dailyMarkets
	}
	ids, err := brokerSymbols(root)
	if err != nil {
		return err
	}
	found := map[string]int64{}
	for _, n := range names {
		if id, ok := ids[strings.ToUpper(n)]; ok {
			found[n] = id
		} else {
			fmt.Println("not found:", n)
		}
	}
	return printSpecs(found, sample)
}
