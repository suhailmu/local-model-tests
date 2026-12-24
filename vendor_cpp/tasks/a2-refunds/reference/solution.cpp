// Reference solution for a2-refunds. C++20, Apple clang / libc++.
#include <cstdint>
#include <iostream>
#include <sstream>
#include <string>

namespace {

struct Date {
    int y, m, d;
};

bool leap(int y) { return (y % 4 == 0 && y % 100 != 0) || y % 400 == 0; }

int days_in_month(int y, int m) {
    static const int days[] = {31, 28, 31, 30, 31, 30, 31, 31, 30, 31, 30, 31};
    return (m == 2 && leap(y)) ? 29 : days[m - 1];
}

long long days_from_civil(int y, unsigned m, unsigned d) {
    y -= m <= 2;
    const int era = (y >= 0 ? y : y - 399) / 400;
    const unsigned yoe = static_cast<unsigned>(y - era * 400);
    const unsigned doy = (153 * (m + (m > 2 ? -3 : 9)) + 2) / 5 + d - 1;
    const unsigned doe = yoe * 365 + yoe / 4 - yoe / 100 + doy;
    return static_cast<long long>(era) * 146097 + static_cast<long long>(doe) - 719468;
}

Date parse_date(const std::string& s) {
    return {std::stoi(s.substr(0, 4)), std::stoi(s.substr(5, 2)), std::stoi(s.substr(8, 2))};
}

long long serial(const Date& x) { return days_from_civil(x.y, x.m, x.d); }
long long month_index(const Date& x) { return x.y * 12LL + (x.m - 1); }

long long refund(const std::string& plan, long long price, long long setup, const Date& joined,
                 const Date& cancelled) {
    const long long day_no = serial(cancelled) - serial(joined) + 1;
    if (day_no <= 14) {
        if (plan == "annual") return setup + price;
        // signup charge + one monthly charge per 1st after the join date, up to the cancel date
        const long long firsts = month_index(cancelled) - month_index(joined);
        return setup + price * (1 + firsts);
    }
    const long long d = days_in_month(cancelled.y, cancelled.m);
    const long long u = d - cancelled.d;  // days after the cancel day
    if (plan == "monthly") return price * u / d;
    const int start_year = cancelled.m >= joined.m ? cancelled.y : cancelled.y - 1;
    const long long end = start_year * 12LL + (joined.m - 1) + 11;
    const long long months_left = end - month_index(cancelled);
    // exact value: price/12 * (months_left + u/d); floor once
    return price * (months_left * d + u) / (12 * d);
}

}  // namespace

int main() {
    std::ios::sync_with_stdio(false);
    std::string line;
    while (std::getline(std::cin, line)) {
        if (!line.empty() && line.back() == '\r') line.pop_back();
        if (line.empty()) continue;
        std::istringstream in(line);
        std::string id, plan, joined, cancelled;
        long long price, setup;
        in >> id >> plan >> price >> setup >> joined >> cancelled;
        std::cout << id << ' ' << refund(plan, price, setup, parse_date(joined), parse_date(cancelled)) << '\n';
    }
    return 0;
}
