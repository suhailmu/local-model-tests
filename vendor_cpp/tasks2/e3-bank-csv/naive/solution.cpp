// Plausible wrong solution for e3-bank-csv: handles quotes and commas, but reads one physical line per
// record, so a line break inside a quoted field splits the record. Fails sample, line-breaks and large.
#include <algorithm>
#include <cstdio>
#include <iostream>
#include <iterator>
#include <map>
#include <string>
#include <vector>

static std::string fmt(long long v) {
    std::string sign = v < 0 ? "-" : "";
    unsigned long long a = v < 0 ? 0ULL - static_cast<unsigned long long>(v) : static_cast<unsigned long long>(v);
    char buf[64];
    std::snprintf(buf, sizeof buf, "%s%llu.%02llu", sign.c_str(), a / 100, a % 100);
    return buf;
}

static long long to_cents(const std::string& s) {
    bool neg = false;
    long long whole = 0, frac = 0;
    int frac_digits = -1;
    for (char c : s) {
        if (c == '-') neg = true;
        else if (c == '.') frac_digits = 0;
        else if (c >= '0' && c <= '9') {
            if (frac_digits < 0) whole = whole * 10 + (c - '0');
            else { frac = frac * 10 + (c - '0'); ++frac_digits; }
        }
    }
    while (frac_digits >= 0 && frac_digits < 2) { frac *= 10; ++frac_digits; }
    long long v = whole * 100 + frac;
    return neg ? -v : v;
}

int main() {
    std::string text((std::istreambuf_iterator<char>(std::cin)), std::istreambuf_iterator<char>());
    if (text.size() >= 3 && text.compare(0, 3, "\xEF\xBB\xBF") == 0) text.erase(0, 3);

    std::vector<std::vector<std::string>> recs;
    std::vector<std::string> rec;
    std::string field;
    bool in_q = false, at_start = true;
    const std::size_t n = text.size();
    for (std::size_t i = 0; i < n; ++i) {
        char c = text[i];
        if (in_q && (c == '\r' || c == '\n')) in_q = false;  // reads the file line by line
        if (in_q) {
            if (c == '"') {
                if (i + 1 < n && text[i + 1] == '"') { field += '"'; ++i; }
                else in_q = false;
            } else {
                field += c;
            }
            continue;
        }
        if (c == '"' && at_start) { in_q = true; at_start = false; continue; }
        if (c == ',') { rec.push_back(field); field.clear(); at_start = true; continue; }
        if (c == '\r' || c == '\n') {
            if (c == '\r' && i + 1 < n && text[i + 1] == '\n') ++i;
            if (!rec.empty() || !field.empty() || !at_start) {
                rec.push_back(field);
                recs.push_back(rec);
            }
            rec.clear(); field.clear(); at_start = true;
            continue;
        }
        field += c;
        at_start = false;
    }
    if (!rec.empty() || !field.empty() || !at_start) { rec.push_back(field); recs.push_back(rec); }
    if (recs.empty()) return 0;

    auto col = [&](const std::string& name) {
        const auto& h = recs[0];
        for (std::size_t k = 0; k < h.size(); ++k) if (h[k] == name) return static_cast<long>(k);
        return -1L;
    };
    const long c_amount = col("Amount"), c_cat = col("Category"), c_status = col("Status");
    std::map<std::string, std::pair<long long, long long>> by_cat;  // byte order: count, cents
    long long n_all = 0, sum_all = 0;
    for (std::size_t r = 1; r < recs.size(); ++r) {
        const auto& f = recs[r];
        auto get = [&](long k) { return (k >= 0 && static_cast<std::size_t>(k) < f.size()) ? f[k] : std::string(); };
        if (get(c_status) == "Pending") continue;
        std::string cat = get(c_cat);
        if (cat.empty()) cat = "Uncategorized";
        long long v = to_cents(get(c_amount));
        auto& e = by_cat[cat];
        e.first += 1;
        e.second += v;
        ++n_all;
        sum_all += v;
    }
    std::string out;
    for (auto& [cat, e] : by_cat) out += cat + "\t" + std::to_string(e.first) + "\t" + fmt(e.second) + "\n";
    out += "TOTAL\t" + std::to_string(n_all) + "\t" + fmt(sum_all) + "\n";
    std::fwrite(out.data(), 1, out.size(), stdout);
}
