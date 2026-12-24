// Reference solution for a1-stuck-payments. C++20, Apple clang / libc++.
#include <algorithm>
#include <cctype>
#include <climits>
#include <cstdio>
#include <iostream>
#include <map>
#include <string>
#include <tuple>
#include <unordered_map>
#include <vector>

namespace {

long long days_from_civil(int y, unsigned m, unsigned d) {
    y -= m <= 2;
    const int era = (y >= 0 ? y : y - 399) / 400;
    const unsigned yoe = static_cast<unsigned>(y - era * 400);
    const unsigned doy = (153 * (m + (m > 2 ? -3 : 9)) + 2) / 5 + d - 1;
    const unsigned doe = yoe * 365 + yoe / 4 - yoe / 100 + doy;
    return static_cast<long long>(era) * 146097 + static_cast<long long>(doe) - 719468;
}

bool digits(const std::string& s, size_t i, size_t n) {
    for (size_t k = i; k < i + n; ++k)
        if (!std::isdigit(static_cast<unsigned char>(s[k]))) return false;
    return true;
}

int num(const std::string& s, size_t i, size_t n) { return std::stoi(s.substr(i, n)); }

// "YYYY-MM-DD<sep>HH:MM:SS" at the start of s -> seconds since epoch.
bool parse_dt(const std::string& s, char sep, long long& out) {
    if (s.size() < 19) return false;
    if (!(digits(s, 0, 4) && s[4] == '-' && digits(s, 5, 2) && s[7] == '-' && digits(s, 8, 2) &&
          s[10] == sep && digits(s, 11, 2) && s[13] == ':' && digits(s, 14, 2) && s[16] == ':' &&
          digits(s, 17, 2)))
        return false;
    out = days_from_civil(num(s, 0, 4), num(s, 5, 2), num(s, 8, 2)) * 86400 + num(s, 11, 2) * 3600LL +
          num(s, 14, 2) * 60LL + num(s, 17, 2);
    return true;
}

std::vector<std::string> split_spaces(const std::string& s) {
    std::vector<std::string> out;
    size_t i = 0;
    while (true) {
        size_t j = s.find(' ', i);
        out.push_back(s.substr(i, j == std::string::npos ? std::string::npos : j - i));
        if (j == std::string::npos) break;
        i = j + 1;
    }
    return out;
}

// key=value with the given key and a non-empty value
bool kv(const std::string& tok, const std::string& key, std::string& val) {
    if (tok.size() <= key.size() + 1 || tok.compare(0, key.size(), key) != 0 || tok[key.size()] != '=')
        return false;
    val = tok.substr(key.size() + 1);
    return true;
}

bool all_digits(const std::string& s) {
    if (s.empty()) return false;
    return std::all_of(s.begin(), s.end(), [](unsigned char c) { return std::isdigit(c); });
}

struct Payment {
    bool created = false;
    std::string merchant;
    long long amount = 0;
    bool sandbox = false;
    std::map<int, long long> sends;  // try -> local time
};

}  // namespace

int main() {
    std::ios::sync_with_stdio(false);
    std::unordered_map<std::string, Payment> pays;
    std::vector<std::tuple<std::string, int, long long>> replies;
    long long now = LLONG_MIN;
    const long long offset = 5 * 3600;  // UTC = local + 5h

    std::string line;
    while (std::getline(std::cin, line)) {
        if (!line.empty() && line.back() == '\r') line.pop_back();
        long long t;
        if (line.size() >= 20 && parse_dt(line, 'T', t) && line[19] == 'Z') {
            if (line.size() < 21 || line[20] != ' ') continue;
            auto tok = split_spaces(line.substr(21));
            std::string pay, tr, res;
            if (tok.size() == 4 && tok[0] == "BANK" && kv(tok[1], "pay", pay) && kv(tok[2], "try", tr) &&
                all_digits(tr) && kv(tok[3], "result", res)) {
                long long local = t - offset;
                now = std::max(now, local);
                replies.emplace_back(pay, std::stoi(tr), local);
            }
        } else if (parse_dt(line, ' ', t)) {
            if (line.size() < 21 || line[19] != ' ') continue;
            std::string rest = line.substr(20);
            size_t w = 0;
            while (w < rest.size() && std::isupper(static_cast<unsigned char>(rest[w]))) ++w;
            if (w == 0 || (w < rest.size() && rest[w] != ' ')) continue;  // not a complete line
            now = std::max(now, t);
            auto tok = split_spaces(rest);
            std::string pay, merch, amt, tr;
            if (tok[0] == "CREATE" && (tok.size() == 4 || (tok.size() == 5 && tok[4] == "env=sandbox")) &&
                kv(tok[1], "pay", pay) && kv(tok[2], "merchant", merch) && kv(tok[3], "amount", amt) &&
                all_digits(amt)) {
                Payment& p = pays[pay];
                p.created = true;
                p.merchant = merch;
                p.amount = std::stoll(amt);
                p.sandbox = tok.size() == 5;
            } else if (tok[0] == "SEND" && tok.size() == 3 && kv(tok[1], "pay", pay) && kv(tok[2], "try", tr) &&
                       all_digits(tr)) {
                pays[pay].sends[std::stoi(tr)] = t;
            }
        }
    }

    std::unordered_map<std::string, bool> heard;
    for (const auto& [pay, tr, t] : replies) {
        auto it = pays.find(pay);
        if (it == pays.end()) continue;
        auto st = it->second.sends.find(tr);
        if (st == it->second.sends.end()) continue;
        long long d = t - st->second;
        if (d >= 0 && d <= 15 * 60) heard[pay] = true;
    }

    std::vector<std::tuple<long long, std::string, std::string>> rows;
    for (const auto& [pay, p] : pays) {
        if (!p.created || p.sandbox || p.sends.empty() || heard.count(pay)) continue;
        long long first = LLONG_MAX, latest = LLONG_MIN;
        for (const auto& [tr, t] : p.sends) {
            first = std::min(first, t);
            latest = std::max(latest, t);
        }
        if (now - latest < 15 * 60) continue;
        char amount[32];
        std::snprintf(amount, sizeof amount, "%lld.%02lld", p.amount / 100, p.amount % 100);
        rows.emplace_back(first, pay,
                          pay + " " + p.merchant + " " + amount + " " + std::to_string(p.sends.size()));
    }
    std::sort(rows.begin(), rows.end());
    for (const auto& r : rows) std::cout << std::get<2>(r) << '\n';
    return 0;
}
