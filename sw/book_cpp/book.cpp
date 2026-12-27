// C++ order book: the software rival for the FPGA.
//
// A plain, common design using only the C++ standard library:
//   std::unordered_map  order ref -> order      (hash table)
//   std::map            price -> total shares   (sorted, so the best price is always first)
// It does the same job as sw/ref_book/trace.py and must write exactly the same CSV.
//
// Build and run from ~/fpga-itch:
//   make -C sw/book_cpp
//   sw/book_cpp/book data/sample.itch data/cpp_bbo.csv SPY QQQ
#include <x86intrin.h>

#include <algorithm>
#include <chrono>
#include <cstdint>
#include <cstdio>
#include <fstream>
#include <functional>
#include <iterator>
#include <map>
#include <set>
#include <string>
#include <unordered_map>
#include <vector>

// Read an n-byte big-endian number.
static inline uint64_t be(const uint8_t* p, int n) {
    uint64_t v = 0;
    for (int i = 0; i < n; i++) v = (v << 8) | p[i];
    return v;
}

struct Bbo {
    uint32_t bid_price = 0, bid_shares = 0, ask_price = 0, ask_shares = 0;
    bool operator==(const Bbo&) const = default;
};

class Book {
    struct Order { bool is_buy; uint32_t price, shares; };
    std::unordered_map<uint64_t, Order> orders;
    std::map<uint32_t, uint32_t, std::greater<>> bids;   // highest price first
    std::map<uint32_t, uint32_t> asks;                   // lowest price first

    template <class Side>
    static void take(Side& side, uint32_t price, uint32_t shares) {
        auto level = side.find(price);
        if ((level->second -= shares) == 0) side.erase(level);
    }

    void add(uint64_t ref, bool is_buy, uint32_t price, uint32_t shares) {
        orders[ref] = {is_buy, price, shares};
        if (is_buy) bids[price] += shares; else asks[price] += shares;
    }

    // Remove some shares, or all of them. Returns the side of the order.
    bool reduce(uint64_t ref, uint32_t shares, bool all) {
        auto it = orders.find(ref);
        if (it == orders.end()) return false;
        Order& o = it->second;
        const bool is_buy = o.is_buy;
        if (all) shares = o.shares;
        if (is_buy) take(bids, o.price, shares); else take(asks, o.price, shares);
        if ((o.shares -= shares) == 0) orders.erase(it);
        return is_buy;
    }

public:
    // Decode one raw ITCH message and update the book. Offsets are from the spec.
    void apply(const uint8_t* m) {
        const uint64_t ref = be(m + 11, 8);
        switch (m[0]) {
            case 'A': case 'F': add(ref, m[19] == 'B', be(m + 32, 4), be(m + 20, 4)); break;
            case 'E': case 'C': case 'X': reduce(ref, be(m + 19, 4), false); break;
            case 'D': reduce(ref, 0, true); break;
            case 'U': {
                const bool is_buy = reduce(ref, 0, true);
                add(be(m + 19, 8), is_buy, be(m + 31, 4), be(m + 27, 4));
                break;
            }
        }
    }

    Bbo bbo() const {
        Bbo b;
        if (!bids.empty()) { b.bid_price = bids.begin()->first; b.bid_shares = bids.begin()->second; }
        if (!asks.empty()) { b.ask_price = asks.begin()->first; b.ask_shares = asks.begin()->second; }
        return b;
    }
};

struct Message { uint32_t num; int stock; const uint8_t* data; };   // one we follow
struct Row { uint32_t num; int stock; Bbo bbo; };                   // one CSV line

// Read the CPU's cycle counter. The fence stops the CPU from reordering work around it.
static inline uint64_t ticks() { _mm_lfence(); uint64_t t = __rdtsc(); _mm_lfence(); return t; }

int main(int argc, char** argv) {
    if (argc < 4) { fprintf(stderr, "usage: %s in.itch out.csv STOCK...\n", argv[0]); return 1; }
    std::ifstream f(argv[1], std::ios::binary);
    if (!f) { fprintf(stderr, "cannot open %s\n", argv[1]); return 1; }
    const std::vector<uint8_t> file((std::istreambuf_iterator<char>(f)), {});
    const std::set<std::string> wanted(argv + 3, argv + argc);

    // 1. Before timing: find the messages for the stocks we follow.
    std::vector<std::string> names;
    std::unordered_map<uint32_t, int> index;             // locate -> position in names
    std::vector<Message> messages;
    const std::string types = "AFECXDU";
    uint32_t num = 0;
    for (size_t pos = 0; pos + 2 <= file.size();) {
        const size_t len = be(&file[pos], 2);
        if (len == 0 || pos + 2 + len > file.size()) break;
        const uint8_t* m = &file[pos + 2];
        pos += 2 + len;
        num++;
        if (types.find(char(m[0])) == std::string::npos) continue;
        const uint32_t locate = be(m + 1, 2);
        if (m[0] == 'A' || m[0] == 'F') {
            std::string stock(reinterpret_cast<const char*>(m + 24), 8);
            stock.erase(stock.find_last_not_of(' ') + 1);
            if (wanted.count(stock) && !index.count(locate)) {
                index[locate] = int(names.size());
                names.push_back(stock);
            }
        }
        if (auto it = index.find(locate); it != index.end()) messages.push_back({num, it->second, m});
    }
    if (messages.empty()) { fprintf(stderr, "no messages for those stocks\n"); return 1; }

    // 2. How fast does the cycle counter run, and how long does reading it take?
    const auto c0 = std::chrono::steady_clock::now();
    const uint64_t t0 = ticks();
    while (std::chrono::steady_clock::now() - c0 < std::chrono::milliseconds(100)) {}
    const double ns = std::chrono::duration<double, std::nano>(std::chrono::steady_clock::now() - c0).count();
    const double ns_per_tick = ns / double(ticks() - t0);
    std::vector<uint64_t> empty(10001);
    for (auto& e : empty) { const uint64_t a = ticks(); e = ticks() - a; }
    std::nth_element(empty.begin(), empty.begin() + 5000, empty.end());
    const uint64_t overhead = empty[5000];

    // 3. The timed part: for each message, decode it, update the book, read the best prices.
    //    Replayed many times with fresh books, to get enough measurements.
    const int passes = 200;
    std::vector<uint64_t> times;
    times.reserve(messages.size() * passes);
    std::vector<Row> rows;
    for (int pass = 0; pass < passes; pass++) {
        std::vector<Book> books(names.size());
        std::vector<Bbo> last(names.size());
        rows.clear();
        for (const Message& m : messages) {
            const uint64_t a = ticks();
            Book& book = books[m.stock];
            book.apply(m.data);
            const Bbo now = book.bbo();
            const bool changed = !(now == last[m.stock]);
            const uint64_t t = ticks() - a;
            times.push_back(t > overhead ? t - overhead : 0);
            if (changed) { rows.push_back({m.num, m.stock, now}); last[m.stock] = now; }
        }
    }

    // 4. Write the CSV, in the same format as trace.py.
    FILE* out = fopen(argv[2], "w");
    if (!out) { fprintf(stderr, "cannot write %s\n", argv[2]); return 1; }
    fprintf(out, "msg_num,stock,bid_price,bid_shares,ask_price,ask_shares\n");
    for (const Row& r : rows)
        fprintf(out, "%u,%s,%u,%u,%u,%u\n", r.num, names[r.stock].c_str(), r.bbo.bid_price,
                r.bbo.bid_shares, r.bbo.ask_price, r.bbo.ask_shares);
    fclose(out);

    // 5. Report.
    std::sort(times.begin(), times.end());
    auto pct = [&](double p) { return double(times[size_t(p * double(times.size() - 1))]) * ns_per_tick; };
    printf("%zu BBO changes written to %s\n", rows.size(), argv[2]);
    printf("%zu messages for these stocks, timed %d times each\n", messages.size(), passes);
    printf("time per message:  median %.0f ns   99%% %.0f ns   99.9%% %.0f ns   worst %.0f ns\n",
           pct(0.5), pct(0.99), pct(0.999), pct(1.0));
}
