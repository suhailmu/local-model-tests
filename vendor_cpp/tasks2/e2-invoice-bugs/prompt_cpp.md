## The current program

```cpp
// invoicer: monthly usage invoices.
// Reads the month, the price lists, the customers and the usage log; prints one invoice per customer.
#include <cstdio>
#include <iostream>
#include <map>
#include <sstream>
#include <string>
#include <vector>

struct PriceList {
    std::map<std::string, double> tiers;  // tier limit ("1000") -> unit price; units up to that limit
    double overPrice = 0;                 // the "*" tier: units above the highest limit
};

struct Customer {
    std::string id;
    std::string name;
    std::map<std::string, long long> used;  // product -> units this month
};

// Cost of q units on a graduated price list: the first tier's units at its price, the next
// tier's units at its price, and so on; units above the highest limit at the "*" price.
static double costOf(const PriceList& pl, long long q) {
    double cost = 0;
    long long prev = 0;
    for (const auto& [limit, price] : pl.tiers) {
        long long upTo = std::stoll(limit);
        if (q <= prev) break;
        long long units = (q < upTo ? q : upTo) - prev;
        cost += units * price;
        prev = upTo;
    }
    if (q > prev) cost += (q - prev) * pl.overPrice;
    return cost;
}

int main() {
    std::string month;
    std::map<std::string, PriceList> prices;
    std::vector<Customer> customers;
    std::map<std::string, std::size_t> customerIndex;

    std::string line;
    while (std::getline(std::cin, line)) {
        if (!line.empty() && line.back() == '\r') line.pop_back();
        std::istringstream in(line);
        std::string kind;
        if (!(in >> kind) || kind[0] == '#') continue;
        if (kind == "MONTH") {
            in >> month;
        } else if (kind == "PRICE") {
            std::string product, limit;
            double price;
            in >> product >> limit >> price;
            if (limit == "*") prices[product].overPrice = price;
            else prices[product].tiers[limit] = price;
        } else if (kind == "CUSTOMER") {
            Customer c;
            in >> c.id;
            std::getline(in >> std::ws, c.name);
            customerIndex[c.id] = customers.size();
            customers.push_back(c);
        } else if (kind == "USE") {
            std::string date, id, product;
            long long qty;
            in >> date >> id >> product >> qty;
            if (date.compare(0, 7, month) != 0) continue;  // another month
            auto it = customerIndex.find(id);
            if (it == customerIndex.end()) continue;       // not one of ours
            if (!prices.count(product)) continue;          // no price list: not billable
            customers[it->second].used[product] += qty;
        }
    }

    for (const Customer& c : customers) {
        if (c.used.empty()) continue;
        std::printf("INVOICE %s %s %s\n", c.id.c_str(), c.name.c_str(), month.c_str());
        double total = 0;
        for (const auto& [product, qty] : c.used) {
            if (qty == 0) continue;
            double amount = costOf(prices[product], qty);
            std::printf("  %s %lld %.2f\n", product.c_str(), qty, amount);
            total += amount;
        }
        std::printf("  TOTAL %.2f\n", total);
    }
    return 0;
}
```
