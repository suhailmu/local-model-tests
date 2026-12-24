// Plausible wrong solution for e4-library-fines: a renewal adds 21 days to the current due date
// (instead of 21 days after the renewal day). Agrees with the sample; fails the renewals group.
#include <algorithm>
#include <cstdio>
#include <iostream>
#include <map>
#include <set>
#include <sstream>
#include <string>
#include <unordered_map>
#include <vector>

static long days_from_civil(long y, unsigned m, unsigned d) {
    y -= m <= 2;
    const long era = (y >= 0 ? y : y - 399) / 400;
    const unsigned yoe = static_cast<unsigned>(y - era * 400);
    const unsigned doy = (153 * (m + (m > 2 ? -3 : 9)) + 2) / 5 + d - 1;
    const unsigned doe = yoe * 365 + yoe / 4 - yoe / 100 + doy;
    return era * 146097 + static_cast<long>(doe) - 719468;
}

static long parse_date(const std::string& s) {
    return days_from_civil(std::stol(s.substr(0, 4)), std::stoul(s.substr(5, 2)), std::stoul(s.substr(8, 2)));
}

// 1970-01-01 (day 0) was a Thursday; Sunday when (day + 4) % 7 == 0.
static bool is_sunday(long day) { return ((day % 7) + 7 + 4) % 7 == 0; }

struct Loan {
    std::string card;
    long out = 0;
    long cost = 0;
    long back = -1;
    bool has_back = false;
    std::vector<long> renews;
};

int main() {
    std::ios::sync_with_stdio(false);
    std::cin.tie(nullptr);
    long report = 0;
    std::set<long> holidays;
    std::vector<Loan> loans;
    std::unordered_map<std::string, std::size_t> by_item;
    std::string line;
    while (std::getline(std::cin, line)) {
        if (!line.empty() && line.back() == '\r') line.pop_back();
        std::istringstream in(line);
        std::string kind;
        if (!(in >> kind) || kind[0] == '#') continue;
        if (kind == "REPORT") {
            std::string d;
            in >> d;
            report = parse_date(d);
        } else if (kind == "HOLIDAY") {
            std::string d;
            in >> d;
            holidays.insert(parse_date(d));
        } else if (kind == "LOAN" || kind == "RENEW") {
            std::map<std::string, std::string> kv;
            std::string tok;
            while (in >> tok) {
                auto eq = tok.find('=');
                kv[tok.substr(0, eq)] = tok.substr(eq + 1);
            }
            if (kind == "LOAN") {
                Loan l;
                l.card = kv["card"];
                l.out = parse_date(kv["out"]);
                const std::string& c = kv["cost"];
                auto dot = c.find('.');
                l.cost = std::stol(c.substr(0, dot)) * 100 + std::stol(c.substr(dot + 1));
                if (kv.count("back")) {
                    l.has_back = true;
                    l.back = parse_date(kv["back"]);
                }
                by_item[kv["item"]] = loans.size();
                loans.push_back(l);
            } else {
                loans[by_item[kv["item"]]].renews.push_back(parse_date(kv["on"]));
            }
        }
    }
    auto closed = [&](long day) { return is_sunday(day) || holidays.count(day) > 0; };
    auto move = [&](long day) {
        while (closed(day)) ++day;
        return day;
    };
    std::map<std::string, std::pair<long, int>> owed;  // card -> (cents, items fined)
    for (const Loan& l : loans) {
        long due = move(l.out + 21);
        for (long r : l.renews)
            if (r <= due) due = move(due + 21);
        long end = l.has_back ? l.back : report;
        long fine = 0;
        if (end > due + 2) {
            long days = 0;
            for (long d = due + 1; d <= end; ++d)
                if (!closed(d)) ++days;
            fine = 25 * days;
        }
        fine = std::min({fine, l.cost, 1000L});
        if (l.card[0] == 'J') fine /= 2;
        auto& o = owed[l.card];
        o.first += fine;
        if (fine > 0) ++o.second;
    }
    std::vector<std::pair<std::string, std::pair<long, int>>> rows;
    for (auto& [card, v] : owed)
        if (v.first >= 100) rows.push_back({card, v});
    std::sort(rows.begin(), rows.end(), [](const auto& a, const auto& b) {
        if (a.second.first != b.second.first) return a.second.first > b.second.first;
        return a.first < b.first;
    });
    for (auto& [card, v] : rows)
        std::printf("%s %d %ld.%02ld\n", card.c_str(), v.second, v.first / 100, v.first % 100);
}
