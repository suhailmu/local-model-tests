// Reference fix of naive/buggy.cpp, minimal changes:
// 1. totals in 64 bits (a store's total and the day's total exceed 2^31 on big days);
// 2. remember the biggest sale's store id, not a pointer into the vector
//    (push_back reallocates and std::sort moves elements, so the pointer goes stale).
#include <algorithm>
#include <iostream>
#include <unordered_map>
#include <vector>

struct Store {
    int id;
    long long total;  // cents
};

int main() {
    std::ios::sync_with_stdio(false);
    std::cin.tie(nullptr);

    int n;
    std::cin >> n;

    std::vector<Store> stores;
    std::unordered_map<int, std::size_t> slot;  // store id -> index in stores
    long long grand = 0;
    int biggest = 0;
    int biggestStore = 0;

    for (int i = 0; i < n; ++i) {
        int id, cents;
        std::cin >> id >> cents;
        auto it = slot.find(id);
        if (it == slot.end()) {
            it = slot.emplace(id, stores.size()).first;
            stores.push_back({id, 0});
        }
        Store& s = stores[it->second];
        s.total += cents;
        grand += cents;
        if (cents > biggest) {
            biggest = cents;
            biggestStore = id;
        }
    }

    std::sort(stores.begin(), stores.end(),
              [](const Store& a, const Store& b) { return a.id < b.id; });
    for (const Store& s : stores) std::cout << s.id << ' ' << s.total << '\n';
    std::cout << "count " << n << '\n';
    std::cout << "total " << grand << '\n';
    std::cout << "biggest " << biggestStore << ' ' << biggest << '\n';
}
