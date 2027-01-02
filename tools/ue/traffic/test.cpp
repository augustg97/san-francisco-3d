// runs the traffic for some minutes and looks for crashes, jams and people hit
#include "SFTraffic.h"
#include <chrono>
#include <cmath>
#include <cstdio>
#include <cstdlib>
#include <fstream>
#include <iterator>
#include <map>
#include <set>
int main(int n, char **v) {
  std::ifstream f(v[1], std::ios::binary);
  std::string s((std::istreambuf_iterator<char>(f)), {});
  SFTraffic t;
  if (!t.Load(s.data(), s.size())) {
    printf("%s\n", t.Error().c_str());
    return 1;
  }
  int cars = atoi(v[2]), men = atoi(v[3]);
  float min_ = atof(v[4]);
  unsigned seed = n > 5 ? atoi(v[5]) : 1;
  FILE *rec = n > 6 ? fopen(v[6], "wb") : nullptr;
  t.Start(cars, men, seed);
  auto box = [](const SFCar &a, const SFCar &b) {
    float w = .9f;
    for (int k = 0; k < 2; ++k) {
      const SFCar &p = k ? a : b, &q = k ? b : a;
      float c = cosf(p.yaw), d = sinf(p.yaw), x = q.x - p.x, y = q.y - p.y, u = x * c + y * d, z = -x * d + y * c, r = q.yaw - p.yaw,
            lw = p.kind ? 1.2f : w, ow = q.kind ? 1.2f : w;
      float eu = q.length / 2 * .96f * fabsf(cosf(r)) + ow * fabsf(sinf(r)), ez = q.length / 2 * .96f * fabsf(sinf(r)) + ow * fabsf(cosf(r));
      if (fabsf(u) > p.length / 2 * .96f + eu || fabsf(z) > lw + ez) return false;
    }
    return true;
  };
  std::map<std::pair<int, int>, int> hit;
  std::map<std::string, int> where;
  std::set<std::pair<int, int>> ran;
  double sp = 0;
  long ns = 0, slow = 0;
  int steps = int(min_ * 60 * 20);
  double jump = 0, wjm = 0;
  long wj = 0, di = 0, du = 0;
  std::vector<SFWalker> wo = t.Walkers();
  std::vector<SFCar> old = t.Cars();
  std::map<std::string, int> why;
  double cpu = 0;
  for (int i = 0; i < steps; ++i) {
    auto a0 = std::chrono::steady_clock::now();
    t.Step(.05f);
    for (size_t w = 0; w < t.Walkers().size(); ++w) {
      const SFWalker &b = t.Walkers()[w];
      if (b.active && wo[w].active) {
        double d = hypot(b.x - wo[w].x, b.y - wo[w].y);
        if (d > .16) ++wj;
        wjm = std::max(wjm, d);
      }
      if (b.active != wo[w].active && i) (b.active ? du : di)++;
    }
    wo = t.Walkers();
    cpu += std::chrono::duration<double>(std::chrono::steady_clock::now() - a0).count();
    auto &C = t.Cars();
    for (size_t a = 0; a < C.size(); ++a)
      if (C[a].active) {
        sp += C[a].speed;
        ++ns;
        slow += C[a].speed < .2f;
        if (old[a].active) {
          double d = hypot(C[a].x - old[a].x, C[a].y - old[a].y);
          if (d < 30 && d > jump && d > C[a].speed * .05 + .25) jump = d;
        }
      }
    if (i % 4 == 0)
      for (size_t a = 0; a < C.size(); ++a)
        if (C[a].active)
          for (size_t b = 0; b < a; ++b)
            if (C[b].active && fabsf(C[a].x - C[b].x) < 13 && fabsf(C[a].y - C[b].y) < 13 && box(C[a], C[b]) && fabsf(C[a].z - C[b].z) < 3) {
              if (!hit[{(int)a, (int)b}]++) {
                char z[200];
                snprintf(z, 200, "kinds %d %d | %s | %s", C[a].kind, C[b].kind, t.Why(a).c_str(), t.Why(b).c_str());
                where[z]++;
                if (where.size() < 16 && where[z] == 1)
                  printf("  t%.0f at %.0f %.0f: %s | lanes %d %d yaw %.1f %.1f v %.1f %.1f d %.1f\n", i * .05, C[a].x, C[a].y, z, C[a].lane,
                         C[b].lane, C[a].yaw, C[b].yaw, C[a].speed, C[b].speed, hypotf(C[a].x - C[b].x, C[a].y - C[b].y));
                if (getenv("DUMP")) printf("%s%s", t.Dump(a).c_str(), t.Dump(b).c_str());
              }
            }
    if (i % 4 == 0)
      for (size_t a = 0; a < C.size(); ++a)
        if (C[a].active && C[a].speed > .6f) {
          float c = cosf(C[a].yaw), d = sinf(C[a].yaw);
          auto &W = t.Walkers();
          for (size_t b = 0; b < W.size(); ++b) {
            float x = W[b].x - C[a].x, y = W[b].y - C[a].y;
            if (fabsf(x) > 7 || fabsf(y) > 7 || fabsf(W[b].z - C[a].z) > 3) continue;
            if (fabsf(x * c + y * d) < C[a].length / 2 + .1f && fabsf(-x * d + y * c) < (C[a].kind ? 1.25f : .95f))
              if (ran.insert({(int)a, (int)b}).second && ran.size() < 6)
                printf("  t%.0f person hit at %.1f %.1f: %s | %s\n", i * .05, W[b].x, W[b].y, t.Why(a).c_str(), (t.WhyWalker(b) + t.Dump(a)).c_str());
          }
        }
    if (i == steps - 1)
      for (size_t a = 0; a < C.size(); ++a)
        if (C[a].active && C[a].speed < .2f) why[t.Why(a).substr(0, t.Why(a).find(" on "))]++;
    if (rec && i % 4 == 0) {
      for (auto &c : C) {
        float q[6] = {c.x, c.y, c.yaw, c.length, c.active ? 1.f : 0.f, float(c.kind) + (c.brake ? .5f : 0)};
        fwrite(q, 4, 6, rec);
      }
      for (auto &w : t.Walkers()) {
        float q[6] = {w.x, w.y, w.yaw, w.speed, w.active ? 1.f : 0.f, 0};
        fwrite(q, 4, 6, rec);
      }
    }
    old = C;
  }
  int a = 0;
  {
    int q[8] = {}, inside = 0;
    for (auto &w : t.Walkers()) w.active ? ++q[w.act] : ++inside;
    printf("people: %d walk or wait, phone %d, talk %d, window %d, bus stop %d, sit %d, at a door %d, inside or on a bus %d; jumps %ld, largest %.2f m; got on %ld, off %ld, in %ld, out %ld\n", q[0], q[1], q[2],
           q[3], q[4], q[5], q[6], inside, wj, wjm, t.stats.gotOn, t.stats.gotOff, di, du);
  }
  for (auto &c : t.Cars()) a += c.active;
  printf("%.0f min, %d cars, %d people: %d on the road, mean speed %.1f m/s, standing %.0f%%, car crashes %zu, people hit %zu, stuck and moved %ld, "
         "came %ld left %ld, red run %ld, largest jump %.2f m, %.3f ms a step\n",
         min_, cars, men, a, sp / ns, 100. * slow / ns, hit.size(), ran.size(), t.stats.rescued, t.stats.entered, t.stats.left, t.stats.redRun, jump,
         cpu * 1000 / steps);
  for (auto &l : t.log) printf("stuck %s", l.c_str());
  for (auto &w : why) printf("  standing: %s %d\n", w.first.c_str(), w.second);
}
