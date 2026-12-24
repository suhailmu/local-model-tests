## The current program (stockd.cpp)

```cpp
// stockd: replays the warehouse's stock commands and prints what happened.
#include <algorithm>
#include <iostream>
#include <map>
#include <sstream>
#include <string>
#include <vector>

// sku -> location -> units on hand
using Stock = std::map<std::string, std::map<std::string, long long>>;

static long long onHand(const Stock& stock, const std::string& sku) {
    auto it = stock.find(sku);
    if (it == stock.end()) return 0;
    long long total = 0;
    for (const auto& [loc, n] : it->second) total += n;
    return total;
}

// Reads exactly the given number of words from the rest of the line; false if there are fewer or more.
static bool words(std::istringstream& in, std::vector<std::string>& out, std::size_t count) {
    out.clear();
    std::string w;
    while (in >> w) out.push_back(w);
    return out.size() == count;
}

// A quantity is a positive whole number.
static bool quantity(const std::string& s, long long& q) {
    if (s.empty() || s.size() > 12) return false;
    for (char c : s)
        if (c < '0' || c > '9') return false;
    q = std::stoll(s);
    return q > 0;
}

// Picks units from the locations holding the most first (ties: location name order).
static std::string pick(Stock& stock, const std::string& sku, long long qty) {
    std::vector<std::pair<std::string, long long>> locs(stock[sku].begin(), stock[sku].end());
    std::stable_sort(locs.begin(), locs.end(), [](const auto& a, const auto& b) { return a.second > b.second; });
    std::string taken;
    for (const auto& [loc, n] : locs) {
        if (qty == 0) break;
        long long take = std::min(qty, n);
        if (take == 0) continue;
        stock[sku][loc] -= take;
        qty -= take;
        taken += " " + loc + ":" + std::to_string(take);
    }
    return taken;
}

int main() {
    Stock stock;
    std::string line;
    long long lineNo = 0;
    while (std::getline(std::cin, line)) {
        ++lineNo;
        if (!line.empty() && line.back() == '\r') line.pop_back();
        std::istringstream in(line);
        std::string cmd;
        if (!(in >> cmd)) continue;  // blank line
        std::vector<std::string> a;
        long long q = 0;
        if (cmd == "RECEIVE" && words(in, a, 3) && quantity(a[1], q)) {
            stock[a[0]][a[2]] += q;
        } else if (cmd == "SHIP" && words(in, a, 3) && quantity(a[2], q)) {
            const std::string& order = a[0];
            const std::string& sku = a[1];
            long long have = onHand(stock, sku);
            if (have < q) {
                std::cout << "REJECT " << order << " " << sku << " short " << (q - have) << "\n";
            } else {
                std::cout << "SHIP " << order << " " << sku << pick(stock, sku, q) << "\n";
            }
        } else if (cmd == "MOVE" && words(in, a, 4) && quantity(a[1], q)) {
            const std::string &sku = a[0], &from = a[2], &to = a[3];
            long long there = stock[sku][from];
            if (there < q) {
                std::cout << "REJECT MOVE " << sku << " " << from << " short " << (q - there) << "\n";
            } else {
                stock[sku][from] -= q;
                stock[sku][to] += q;
            }
        } else if (cmd == "COUNT" && words(in, a, 3) && (a[2] == "0" || quantity(a[2], q))) {
            const std::string &sku = a[0], &loc = a[1];
            long long counted = a[2] == "0" ? 0 : q;
            long long delta = counted - stock[sku][loc];
            stock[sku][loc] = counted;
            if (delta != 0)
                std::cout << "ADJUST " << sku << " " << loc << " " << (delta > 0 ? "+" : "") << delta << "\n";
        } else if (cmd == "REPORT" && words(in, a, 0)) {
            for (const auto& [sku, locs] : stock) {
                long long total = onHand(stock, sku);
                if (total == 0) continue;
                std::cout << sku << " " << total << "\n";
                for (const auto& [loc, n] : locs)
                    if (n != 0) std::cout << "  " << loc << " " << n << "\n";
            }
            std::cout << "END\n";
        } else {
            std::cout << "ERROR line " << lineNo << "\n";
        }
    }
    return 0;
}
```
