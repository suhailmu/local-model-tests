// Reference for e5-speed-up-dedupe: the same output as naive/solution.cpp, in O(n) expected time.
// The old loop merges a line into the FIRST kept contact (lowest index) whose normalised email or phone
// equals the line's. Kept contacts only ever gain an email or phone (when theirs is empty), so an index
// from key to the lowest kept index holding it, updated when a field is filled in, gives the same answer.
#include <cstdio>
#include <iostream>
#include <string>
#include <unordered_map>
#include <vector>

struct Contact {
    std::string name, email, phone;
    int merged = 0;
};

static std::string trim(const std::string& s) {
    std::size_t b = s.find_first_not_of(' ');
    if (b == std::string::npos) return "";
    std::size_t e = s.find_last_not_of(' ');
    return s.substr(b, e - b + 1);
}

static std::string normEmail(const std::string& raw) {
    std::string e;
    for (char c : trim(raw)) e += (c >= 'A' && c <= 'Z') ? static_cast<char>(c - 'A' + 'a') : c;
    std::size_t at = e.rfind('@');
    if (at != std::string::npos && e.compare(at, std::string::npos, "@gmail.com") == 0) {
        std::string local;
        for (std::size_t i = 0; i < at; ++i) {
            if (e[i] == '+') break;
            if (e[i] != '.') local += e[i];
        }
        e = local + e.substr(at);
    }
    return e;
}

static std::string normPhone(const std::string& raw) {
    std::string d;
    for (char c : raw)
        if (c >= '0' && c <= '9') d += c;
    if (d.size() == 11 && d[0] == '1') d = d.substr(1);
    if (d.size() < 7) return "";
    return d;
}

static void index_min(std::unordered_map<std::string, std::size_t>& m, const std::string& key, std::size_t i) {
    if (key.empty()) return;
    auto it = m.find(key);
    if (it == m.end()) m.emplace(key, i);
    else if (i < it->second) it->second = i;
}

int main() {
    std::ios::sync_with_stdio(false);
    std::cin.tie(nullptr);
    std::vector<Contact> kept;
    std::unordered_map<std::string, std::size_t> byEmail, byPhone;
    byEmail.reserve(1 << 19);
    byPhone.reserve(1 << 19);
    std::string line;
    long long totalMerged = 0, skipped = 0;
    while (std::getline(std::cin, line)) {
        if (!line.empty() && line.back() == '\r') line.pop_back();
        if (line.empty()) continue;
        std::size_t t1 = line.find('\t');
        std::size_t t2 = t1 == std::string::npos ? std::string::npos : line.find('\t', t1 + 1);
        if (t1 == std::string::npos || t2 == std::string::npos || line.find('\t', t2 + 1) != std::string::npos) {
            ++skipped;
            continue;
        }
        Contact c;
        c.name = trim(line.substr(0, t1));
        c.email = trim(line.substr(t1 + 1, t2 - t1 - 1));
        c.phone = trim(line.substr(t2 + 1));
        const std::string ce = normEmail(c.email), cp = normPhone(c.phone);
        std::size_t target = kept.size();
        if (!ce.empty()) {
            auto it = byEmail.find(ce);
            if (it != byEmail.end() && it->second < target) target = it->second;
        }
        if (!cp.empty()) {
            auto it = byPhone.find(cp);
            if (it != byPhone.end() && it->second < target) target = it->second;
        }
        if (target == kept.size()) {
            kept.push_back(c);
            index_min(byEmail, ce, target);
            index_min(byPhone, cp, target);
            continue;
        }
        Contact& k = kept[target];
        if (k.email.empty() && !c.email.empty()) {
            k.email = c.email;
            index_min(byEmail, ce, target);
        }
        if (k.phone.empty() && !c.phone.empty()) {
            k.phone = c.phone;
            index_min(byPhone, cp, target);
        }
        if (c.name.size() > k.name.size()) k.name = c.name;
        ++k.merged;
        ++totalMerged;
    }
    std::string out;
    out.reserve(kept.size() * 48 + 64);
    for (const Contact& k : kept) {
        out += k.name; out += '\t'; out += k.email; out += '\t'; out += k.phone; out += '\t';
        out += std::to_string(k.merged); out += '\n';
    }
    out += "kept " + std::to_string(kept.size()) + " merged " + std::to_string(totalMerged) + " skipped " +
           std::to_string(skipped) + "\n";
    std::fwrite(out.data(), 1, out.size(), stdout);
}
