
## Symptoms

On big days the job sometimes crashes, and some of the numbers it prints are wrong (we have seen negative totals).

## How your fix is tested

It is run on test days of up to 2,000,000 transactions, with a limit of 30 seconds and 256 MB per day. It is also compiled with `-fsanitize=address,undefined` and run on the smaller test days; any sanitizer report counts as a failure.

## The current program

```cpp
#include <algorithm>
#include <iostream>
#include <unordered_map>
#include <vector>

struct Store {
    int id;
    int total;  // cents
};

int main() {
    std::ios::sync_with_stdio(false);
    std::cin.tie(nullptr);

    int n;
    std::cin >> n;

    std::vector<Store> stores;
    std::unordered_map<int, std::size_t> slot;  // store id -> index in stores
    int grand = 0;
    int biggest = 0;
    const Store* biggestStore = nullptr;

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
            biggestStore = &s;
        }
    }

    std::sort(stores.begin(), stores.end(),
              [](const Store& a, const Store& b) { return a.id < b.id; });
    for (const Store& s : stores) std::cout << s.id << ' ' << s.total << '\n';
    std::cout << "count " << n << '\n';
    std::cout << "total " << grand << '\n';
    std::cout << "biggest " << biggestStore->id << ' ' << biggest << '\n';
}
```
