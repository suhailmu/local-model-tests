// Reference for e2-invoice-bugs: naive/buggy.cpp with its three bugs fixed.
// 1. Tier limits are compared as numbers, not as strings ("500" < "1000").
// 2. Money is exact: prices in ten-thousandths of a dollar, each line rounded to the cent (half up),
//    and the total is the sum of the rounded lines.
// 3. Every customer gets an invoice, even with no usage this month.
#include <cstdio>
#include <iostream>
#include <map>
#include <sstream>
#include <string>
#include <vector>

struct PriceList {
    std::map<long long, long long> tiers;  // tier limit -> unit price in 1/10000 dollar
    long long overPrice = 0;
};

struct Customer {
    std::string id;
    std::string name;
    std::map<std::string, long long> used;
};

static long long parsePrice(const std::string& s) {  // "0.0125" -> 125, "2" -> 20000, "1.5" -> 15000
    std::size_t dot = s.find('.');
    long long whole = std::stoll(s.substr(0, dot));
    long long frac = 0;
    int digits = 0;
    if (dot != std::string::npos)
        for (std::size_t i = dot + 1; i < s.size(); ++i, ++digits) frac = frac * 10 + (s[i] - '0');
    while (digits < 4) { frac *= 10; ++digits; }
    return whole * 10000 + frac;
}

static long long costOf(const PriceList& pl, long long q) {  // 1/10000 dollar
    long long cost = 0, prev = 0;
    for (const auto& [upTo, price] : pl.tiers) {
        if (q <= prev) break;
        cost += ((q < upTo ? q : upTo) - prev) * price;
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
            std::string product, limit, price;
            in >> product >> limit >> price;
            if (limit == "*") prices[product].overPrice = parsePrice(price);
            else prices[product].tiers[std::stoll(limit)] = parsePrice(price);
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
            if (date.compare(0, 7, month) != 0) continue;
            auto it = customerIndex.find(id);
            if (it == customerIndex.end()) continue;
            if (!prices.count(product)) continue;
            customers[it->second].used[product] += qty;
        }
    }
    for (const Customer& c : customers) {
        std::printf("INVOICE %s %s %s\n", c.id.c_str(), c.name.c_str(), month.c_str());
        long long total = 0;
        for (const auto& [product, qty] : c.used) {
            if (qty == 0) continue;
            long long cents = (costOf(prices[product], qty) + 50) / 100;
            std::printf("  %s %lld %lld.%02lld\n", product.c_str(), qty, cents / 100, cents % 100);
            total += cents;
        }
        std::printf("  TOTAL %lld.%02lld\n", total / 100, total % 100);
    }
    return 0;
}
