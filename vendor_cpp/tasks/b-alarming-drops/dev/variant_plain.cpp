// Plausible plain model answer: std::cin with sync off, recursive merge sort on std::vector.
#include <iostream>
#include <vector>
using namespace std;

long long mergeCount(vector<long long>& v, vector<long long>& tmp, int lo, int hi) {
    if (hi - lo <= 1) return 0;
    int mid = (lo + hi) / 2;
    long long c = mergeCount(v, tmp, lo, mid) + mergeCount(v, tmp, mid, hi);
    int i = lo, j = mid, k = lo;
    while (i < mid && j < hi) {
        if (v[i] <= v[j]) tmp[k++] = v[i++];
        else { c += mid - i; tmp[k++] = v[j++]; }
    }
    while (i < mid) tmp[k++] = v[i++];
    while (j < hi) tmp[k++] = v[j++];
    for (int t = lo; t < hi; ++t) v[t] = tmp[t];
    return c;
}

int main() {
    ios::sync_with_stdio(false);
    cin.tie(nullptr);
    int n;
    cin >> n;
    vector<long long> b(n), tmp(n);
    for (int i = 0; i < n; ++i) { long long a; cin >> a; b[i] = a + i; }
    cout << mergeCount(b, tmp, 0, n) << "\n";
}
