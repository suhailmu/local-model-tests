## The current program

```cpp
// contact_dedupe: merges duplicate contacts in the CRM export.
// Input: one contact per line, three tab-separated fields: name, email, phone (any may be empty).
// Output: the contacts we keep, in the order first seen, then a summary line.
#include <iostream>
#include <string>
#include <vector>

struct Contact {
    std::string name;
    std::string email;
    std::string phone;
    int merged = 0;  // how many later lines were merged into this one
};

static std::string trim(const std::string& s) {
    std::size_t b = s.find_first_not_of(' ');
    if (b == std::string::npos) return "";
    std::size_t e = s.find_last_not_of(' ');
    return s.substr(b, e - b + 1);
}

// Emails match case-insensitively. Gmail ignores dots and anything after a '+' in the
// part before the '@', so we do too, but only for gmail.com addresses.
static std::string normEmail(const std::string& raw) {
    std::string e;
    for (char c : trim(raw)) e += (c >= 'A' && c <= 'Z') ? static_cast<char>(c - 'A' + 'a') : c;
    std::size_t at = e.rfind('@');
    if (at != std::string::npos && e.substr(at) == "@gmail.com") {
        std::string local;
        for (std::size_t i = 0; i < at; ++i) {
            if (e[i] == '+') break;
            if (e[i] != '.') local += e[i];
        }
        e = local + e.substr(at);
    }
    return e;
}

// Phones match on their digits. A leading country code 1 on an 11-digit number is dropped.
// Fewer than 7 digits is not a usable phone number, so it never matches anything.
static std::string normPhone(const std::string& raw) {
    std::string d;
    for (char c : raw)
        if (c >= '0' && c <= '9') d += c;
    if (d.size() == 11 && d[0] == '1') d = d.substr(1);
    if (d.size() < 7) return "";
    return d;
}

static std::vector<std::string> splitTabs(const std::string& line) {
    std::vector<std::string> out;
    std::string cur;
    for (char c : line) {
        if (c == '\t') {
            out.push_back(cur);
            cur.clear();
        } else {
            cur += c;
        }
    }
    out.push_back(cur);
    return out;
}

int main() {
    std::vector<Contact> kept;
    std::string line;
    int totalMerged = 0;
    int skipped = 0;
    while (std::getline(std::cin, line)) {
        if (!line.empty() && line.back() == '\r') line.pop_back();
        if (line.empty()) continue;
        std::vector<std::string> f = splitTabs(line);
        if (f.size() != 3) {
            ++skipped;
            continue;
        }
        Contact c;
        c.name = trim(f[0]);
        c.email = trim(f[1]);
        c.phone = trim(f[2]);

        bool found = false;
        for (Contact& k : kept) {
            bool sameEmail = !normEmail(c.email).empty() && normEmail(c.email) == normEmail(k.email);
            bool samePhone = !normPhone(c.phone).empty() && normPhone(c.phone) == normPhone(k.phone);
            if (sameEmail || samePhone) {
                // Merge into the contact we already have: fill in what it is missing,
                // and keep the longer name.
                if (k.email.empty()) k.email = c.email;
                if (k.phone.empty()) k.phone = c.phone;
                if (c.name.size() > k.name.size()) k.name = c.name;
                ++k.merged;
                ++totalMerged;
                found = true;
                break;
            }
        }
        if (!found) kept.push_back(c);
    }
    for (const Contact& k : kept)
        std::cout << k.name << '\t' << k.email << '\t' << k.phone << '\t' << k.merged << '\n';
    std::cout << "kept " << kept.size() << " merged " << totalMerged << " skipped " << skipped << '\n';
    return 0;
}
```
