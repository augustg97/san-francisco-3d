// a person who steps into the road at many places: does anyone drive into them, does the traffic go on afterwards?
#include "SFTraffic.h"
#include <cmath>
#include <cstdio>
#include <fstream>
#include <iterator>
int main(int, char **v) {
  std::ifstream f(v[1], std::ios::binary);
  std::string s((std::istreambuf_iterator<char>(f)), {});
  SFTraffic t;
  if (!t.Load(s.data(), s.size())) return 1;
  t.Start(300, 400, 11);
  for (int i = 0; i < 1200; ++i) t.Step(.05f);
  int hits = 0, tries = 0, inside = 0;
  for (int k = 0; k < 60; ++k) {
    const SFCar &c = t.Cars()[size_t(20 + k * 4)];
    if (!c.active || c.speed < 3) continue;
    float d = c.length / 2 + c.speed * c.speed / 6 + 4, x = c.x + cosf(c.yaw) * d, y = c.y + sinf(c.yaw) * d;
    ++tries;
    t.SetPlayer(x, y, true);
    t.SetFocus(x, y, 120);
    bool h = false;
    for (int i = 0; i < 200; ++i) {
      std::vector<SFCar> o = t.Cars();
      t.Step(.05f);
      for (size_t n = 0; n < o.size(); ++n) {
        const SFCar &q = t.Cars()[n];
        if (q.active != o[n].active && hypotf(q.x - x, q.y - y) < 115) ++inside;
        if (!q.active || q.speed < .3f) continue;
        float u = (x - q.x) * cosf(q.yaw) + (y - q.y) * sinf(q.yaw), w = -(x - q.x) * sinf(q.yaw) + (y - q.y) * cosf(q.yaw);
        if (fabsf(u) < q.length / 2 + .2f && fabsf(w) < 1.15f) h = true;
      }
    }
    hits += h;
    t.SetPlayer(0, 0, false);
  }
  printf("stepped out %d times, hit %d, vehicles that came or went in view %d\n", tries, hits, inside);
}
