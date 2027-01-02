#include "SFTraffic.h"
#include <algorithm>
#include <cmath>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <map>
#include <memory>

// ---------- a small JSON reader
namespace {
struct Js {
  enum K { N, B, D, S, A, O } k = N;
  double d = 0;
  std::string s;
  std::vector<Js> a;
  std::vector<std::pair<std::string, Js>> o;
  const Js *get(const char *n) const {
    for (auto &q : o)
      if (q.first == n) return &q.second;
    return nullptr;
  }
  double num(const char *n, double f) const {
    auto q = get(n);
    return q && (q->k == D || q->k == B) ? q->d : f;
  }
  bool has(const char *n) const {
    auto q = get(n);
    return q && q->k != N;
  }
  std::string str(const char *n) const {
    auto q = get(n);
    return q && q->k == S ? q->s : std::string();
  }
};
struct Rd {
  const char *p, *e;
  bool ok = true;
  void ws() {
    while (p < e && (*p == ' ' || *p == '\n' || *p == '\t' || *p == '\r' || *p == ',' || *p == ':')) ++p;
  }
  Js val(int dep = 0) {
    Js j;
    ws();
    if (p >= e || dep > 40) {
      ok = false;
      return j;
    }
    if (*p == '{') {
      j.k = Js::O;
      ++p;
      for (;;) {
        ws();
        if (p >= e) {
          ok = false;
          break;
        }
        if (*p == '}') {
          ++p;
          break;
        }
        Js n = val(dep + 1);
        if (!ok || n.k != Js::S) {
          ok = false;
          break;
        }
        j.o.emplace_back(std::move(n.s), val(dep + 1));
        if (!ok) break;
      }
    } else if (*p == '[') {
      j.k = Js::A;
      ++p;
      for (;;) {
        ws();
        if (p >= e) {
          ok = false;
          break;
        }
        if (*p == ']') {
          ++p;
          break;
        }
        j.a.push_back(val(dep + 1));
        if (!ok) break;
      }
    } else if (*p == '"') {
      j.k = Js::S;
      ++p;
      while (p < e && *p != '"') {
        if (*p == '\\' && p + 1 < e) ++p;
        j.s += *p++;
      }
      if (p < e)
        ++p;
      else
        ok = false;
    } else if (*p == 't' || *p == 'f') {
      j.k = Js::B;
      j.d = *p == 't';
      p += *p == 't' ? 4 : 5;
    } else if (*p == 'n')
      p += 4;
    else {
      char *q = nullptr;
      std::string t(p, std::min<size_t>(40, size_t(e - p)));
      j.d = strtod(t.c_str(), &q);
      if (q == t.c_str()) {
        ok = false;
        return j;
      }
      p += q - t.c_str();
      j.k = Js::D;
    }
    return j;
  }
};
inline float hyp(float a, float b) { return std::sqrt(a * a + b * b); }
inline float wrap(float a) {
  while (a > 3.14159265f) a -= 6.2831853f;
  while (a < -3.14159265f) a += 6.2831853f;
  return a;
}
template <class T> T clampT(T v, T a, T b) { return v < a ? a : v > b ? b : v; }
} // namespace

float SFTraffic::rnd() {
  rs ^= rs << 13;
  rs ^= rs >> 7;
  rs ^= rs << 17;
  return float((rs >> 11) * (1.0 / 9007199254740992.0));
}
SFTraffic::V3 SFTraffic::on(const std::vector<V3> &p, const std::vector<float> &d, float s) {
  if (s <= 0) {
    float l = d[1] > 0 ? s / d[1] : 0;
    return {p[0].x + (p[1].x - p[0].x) * l, p[0].y + (p[1].y - p[0].y) * l, p[0].z + (p[1].z - p[0].z) * l};
  }
  size_t n = p.size();
  size_t i = size_t(std::upper_bound(d.begin(), d.end(), s) - d.begin());
  i = clampT<size_t>(i, 1, n - 1);
  float l = (s - d[i - 1]) / std::max(1e-4f, d[i] - d[i - 1]);
  return {p[i - 1].x + (p[i].x - p[i - 1].x) * l, p[i - 1].y + (p[i].y - p[i - 1].y) * l, p[i - 1].z + (p[i].z - p[i - 1].z) * l};
}
SFTraffic::V3 SFTraffic::at(const Path &q, float s) const { return on(q.p, q.d, s); }
float SFTraffic::project(const Path &q, float x, float y, float *dist) const {
  float b = 1e9f, bs = 0;
  for (size_t i = 1; i < q.p.size(); ++i) {
    float ax = q.p[i - 1].x, ay = q.p[i - 1].y, dx = q.p[i].x - ax, dy = q.p[i].y - ay, l = dx * dx + dy * dy,
          t = l > 0 ? clampT(((x - ax) * dx + (y - ay) * dy) / l, 0.f, 1.f) : 0;
    float e = hyp(ax + dx * t - x, ay + dy * t - y);
    if (e < b) {
      b = e;
      bs = q.d[i - 1] + t * (q.d[i] - q.d[i - 1]);
    }
  }
  if (dist) *dist = b;
  return bs;
}

bool SFTraffic::Load(const char *json, size_t n) {
  Rd r{json, json + n};
  Js j = r.val();
  if (!r.ok || j.k != Js::O) {
    err = "not a traffic file";
    return false;
  }
  P.clear();
  S.clear();
  W.clear();
  RT.clear();
  J.clear();
  idP.clear();
  idW.clear();
  idS.clear();
  idJ.clear();
  auto put = [](std::vector<int> &m, int id, int i) {
    if (id >= (int)m.size()) m.resize(id + 1, -1);
    m[id] = i;
  };
  auto look = [](const std::vector<int> &m, int id) { return id >= 0 && id < (int)m.size() ? m[id] : -1; };
  auto pts = [](const Js &x, std::vector<V3> &p, std::vector<float> &d, float &len) {
    auto q = x.get("pts");
    if (!q) return false;
    for (auto &a : q->a) {
      if (a.a.size() < 3) return false;
      p.push_back({float(a.a[0].d), float(a.a[1].d), float(a.a[2].d)});
    }
    if (p.size() < 2) return false;
    d.assign(1, 0);
    for (size_t i = 1; i < p.size(); ++i) d.push_back(d.back() + hyp(p[i].x - p[i - 1].x, p[i].y - p[i - 1].y));
    len = d.back();
    return len > 0;
  };
  std::vector<const Js *> src;
  for (const char *g : {"lanes", "turns"}) {
    auto a = j.get(g);
    if (!a) {
      err = std::string("missing ") + g;
      return false;
    }
    for (auto &x : a->a) {
      Path q;
      q.id = int(x.num("id", -1));
      std::string k = x.str("kind");
      q.kind = k == "turn" ? 't' : k == "cable" ? 'k' : k == "bus" ? 'b' : 'c';
      if (q.id < 0 || !pts(x, q.p, q.d, q.len)) {
        err = "bad lane";
        return false;
      }
      q.v = float(x.num("v", 9));
      q.name = x.str("name");
      {
        std::string l_ = x.str("line");
        q.line = l_.empty() ? -1 : l_[0] == 'C' ? 2 : l_[0] == 'h' ? 1 : l_[0] == 'm' ? 0 : 3;
      }
      put(idP, q.id, (int)P.size());
      P.push_back(std::move(q));
      src.push_back(&x);
    }
  }
  auto sg = j.get("signals");
  if (sg)
    for (auto &x : sg->a) {
      Signal s;
      s.id = int(x.num("id", 0));
      s.cycle = x.num("cycle", 60);
      s.off = x.num("off", 0);
      s.yellow = x.num("yellow", 3.5);
      auto g = x.get("green");
      for (size_t a = 0; a < 3 && a < g->a.size(); ++a)
        for (size_t b = 0; b < 2; ++b) s.g[a][b] = g->a[a].a[b].d;
      put(idS, s.id, (int)S.size());
      S.push_back(s);
    }
  auto jn = j.get("junctions");
  if (jn)
    for (auto &x : jn->a) {
      Junc q;
      std::string t = x.str("type");
      q.type = t == "signal" ? 's' : t == "allway" ? 'a' : t == "stop" ? 't' : 'f';
      for (auto &a : x.get("turns")->a) q.turns.push_back(look(idP, int(a.d)));
      for (auto &a : x.get("lanes")->a) q.lanes.push_back(look(idP, int(a.d)));
      for (int t_ : q.turns)
        if (t_ >= 0) P[t_].junction = (int)J.size();
      J.push_back(q);
    }
  for (const char *g : {"walks", "crossings"}) {
    auto a = j.get(g);
    firstCross = (int)W.size();
    if (a)
      for (auto &x : a->a) {
        Walk w;
        w.id = int(x.num("id", -1));
        w.cross = g[0] == 'c';
        if (!pts(x, w.p, w.d, w.len)) {
          err = "bad sidewalk";
          return false;
        }
        w.w = float(x.num("w", 2));
        w.edge = x.num("edge", 0) > 0;
        if (w.cross) {
          auto t = x.get("at");
          w.at0 = float(t->a[0].d);
          w.at1 = float(t->a[1].d);
          if (x.has("sig")) {
            w.sig = look(idS, int(x.num("sig", 0)));
            auto k = x.get("walk");
            w.w0 = k->a[0].d;
            w.w1 = k->a[1].d;
            w.g1 = w.w1 + (w.at1 - w.at0) / 1.07;
          }
        }
        put(idW, w.id, (int)W.size());
        W.push_back(std::move(w));
      }
  }
  for (const char *g : {"walks", "crossings"}) {
    auto a = j.get(g);
    if (a)
      for (auto &x : a->a) {
        int i = look(idW, int(x.num("id", -1)));
        if (i < 0) continue;
        for (int e = 0; e < 2; ++e)
          for (auto &n_ : x.get(e ? "next" : "prev")->a) {
            int k = look(idW, int(n_.d));
            if (k >= 0) W[i].nx[e].push_back(k);
          }
      }
  }
  for (size_t i = 0; i < P.size(); ++i) {
    Path &q = P[i];
    const Js &x = *src[i];
    auto list = [&](const char *k, std::vector<int> &o, const std::vector<int> &m) {
      auto a = x.get(k);
      if (a)
        for (auto &v : a->a) {
          int w = look(m, int(v.d));
          if (w >= 0) o.push_back(w);
        }
    };
    list("next", q.next, idP);
    list("yield", q.yield, idP);
    if (x.has("left")) q.left = look(idP, int(x.num("left", -1)));
    if (x.has("right")) q.right = look(idP, int(x.num("right", -1)));
    q.edgeIn = x.num("edge_in", 0) > 0;
    q.edgeOut = x.num("edge_out", 0) > 0;
    q.onred = x.num("onred", 0) > 0;
    std::string m = x.str("m");
    if (!m.empty()) q.m = m[0];
    if (auto c = x.get("closed"))
      for (auto &h : c->a) {
        q.closed.push_back(float(h.a[0].d));
        q.closed.push_back(float(h.a[1].d));
      }
    if (x.has("sig")) q.sig = look(idS, int(x.num("sig", 0)));
    q.ax = int(x.num("ax", 0));
    if (auto s = x.get("stop"))
      if (s->k == Js::O) {
        std::string t = s->str("type");
        q.stop = t == "signal" ? 's' : t == "stop" ? 't' : 0;
        q.at = float(s->num("at", q.len));
        if (s->has("sig")) q.sig = look(idS, int(s->num("sig", 0)));
        q.ax = int(s->num("ax", 0));
      }
    if (q.kind == 't') {
      q.from = look(idP, int(x.num("from", -1)));
      q.to = look(idP, int(x.num("to", -1)));
    } else
      q.at = q.len;
    if (q.kind == 'k') list("on", q.share, idP);
  }
  for (size_t i = 0; i < P.size(); ++i)
    if (P[i].kind == 'k')
      for (int o : std::vector<int>(P[i].share))
        if (P[o].kind != 'k') P[o].share.push_back((int)i);
  for (size_t i = 0; i < P.size(); ++i)
    if (P[i].kind == 'k') {
      std::vector<int> nr;
      auto a = src[i]->get("near");
      if (a)
        for (auto &v : a->a) {
          int w = look(idP, int(v.d));
          if (w >= 0) P[w].share.push_back((int)i);
        }
    }
  // where two turns meet: along each, from where to where they are closer than two cars' half widths
  for (size_t i = 0; i < P.size(); ++i) {
    Path &q = P[i];
    std::vector<int> cf;
    auto a = src[i]->get("conf");
    if (a)
      for (auto &v : a->a) {
        int o = look(idP, int(v.d));
        if (o >= 0) cf.push_back(o);
      }
    auto meet = [&](int o) {
      const Path &u = P[o];
      const float near_ = u.kind == 'k' || q.kind == 'k' ? 2.6f : 2.1f;
      float a0 = 1e9f, a1 = -1, b0 = 1e9f, b1 = -1;
      for (float s = 0; s <= q.len; s += .5f) {
        V3 c = at(q, s);
        float e, t = project(u, c.x, c.y, &e);
        if (e < near_) {
          a0 = std::min(a0, s);
          a1 = std::max(a1, s);
          b0 = std::min(b0, t);
          b1 = std::max(b1, t);
        }
      }
      for (float k = 0; k <= u.len; k += .5f) {
        V3 c = at(u, k);
        float e, l_ = project(q, c.x, c.y, &e);
        if (e < near_) {
          b0 = std::min(b0, k);
          b1 = std::max(b1, k);
          a0 = std::min(a0, l_);
          a1 = std::max(a1, l_);
        }
      }
      if (a1 < 0) return;
      if (q.kind == 'k' && u.kind == 't' && a1 - a0 > 3) {
        float m_ = (a0 + a1) / 2, n_ = (b0 + b1) / 2;
        V3 c = at(q, m_ - .5f), d = at(q, m_ + .5f), f = at(u, std::max(0.f, n_ - .5f)), g = at(u, std::min(u.len, n_ + .5f));
        if (((d.x - c.x) * (g.x - f.x) + (d.y - c.y) * (g.y - f.y)) > .9f * hyp(g.x - f.x, g.y - f.y)) {
          q.share.push_back(o);
          P[o].share.push_back((int)i);
          return;
        }
      }
      if (q.kind == 'k' && u.kind == 'k' && a1 > q.len - 1.5f && b1 > u.len - 1.5f) {
        if (std::find(q.share.begin(), q.share.end(), o) == q.share.end()) q.share.push_back(o);
        a1 = std::min(a1, a0 + 9);
        b1 = std::min(b1, b0 + 9);
      } // two tracks that join
      // a turn that begins where its own lane and the track end together is no meeting
      auto mine = [&](const Path &k, const Path &t, float k1, float t0) {
        return k.kind == 'k' && t.kind == 't' && t.from >= 0 && k1 > k.len - 1.f && t0 < .6f &&
               std::find(k.share.begin(), k.share.end(), t.from) != k.share.end();
      };
      if (mine(q, u, a1, b0) || mine(u, q, b1, a0)) return;
      q.meet.push_back({o, a0, a1, b0, b1});
    };
    for (int o : cf) meet(o);
  }
  for (size_t i = 0; i < P.size(); ++i)
    if (P[i].kind == 'k')
      for (auto m : std::vector<Path::Meet>(P[i].meet))
        if (P[m.o].kind == 't') P[m.o].meet.push_back({(int)i, m.b0, m.b1, m.a0, m.a1});
  for (size_t i = 0; i < P.size(); ++i) {
    auto a = src[i]->get("cross");
    if (a)
      for (auto &v : a->a) {
        int c = look(idW, int(v.d));
        if (c < 0) continue;
        Path &q = P[i];
        float b = 1e9f, bs = 0, bq = 0;
        for (float s = 0; s <= q.len; s += .25f) {
          V3 k = at(q, s);
          for (float t = W[c].at0; t <= W[c].at1; t += .5f) {
            V3 h = on(W[c].p, W[c].d, t);
            float e = hyp(h.x - k.x, h.y - k.y);
            if (e < b) {
              b = e;
              bs = s;
              bq = t;
            }
          }
        }
        if (b < 1.5f) {
          W[c].by.push_back({(int)i, (int)q.cross.size()});
          q.cross.push_back({c, bs, bq});
        }
      }
    std::sort(P[i].cross.begin(), P[i].cross.end(), [](const Path::Cross &c0, const Path::Cross &c1) { return c0.s < c1.s; });
  }
  // turns into alleys run over the sidewalk
  for (auto &q : P)
    if (q.kind == 't')
      for (size_t w = 0; w < W.size(); ++w)
        for (size_t a = 1; a < q.p.size(); ++a)
          for (size_t b = 1; b < W[w].p.size(); ++b) {
            V3 A = q.p[a - 1], B = q.p[a], E = W[w].p[b - 1], F = W[w].p[b];
            float rx = B.x - A.x, ry = B.y - A.y, sx = F.x - E.x, sy = F.y - E.y, k = rx * sy - ry * sx;
            if (std::fabs(k) < 1e-6f) continue;
            float t = ((E.x - A.x) * sy - (E.y - A.y) * sx) / k, u = ((E.x - A.x) * ry - (E.y - A.y) * rx) / k;
            if (t < 0 || t > 1 || u < 0 || u > 1) continue;
            float cs = q.d[a - 1] + t * (q.d[a] - q.d[a - 1]), cq = W[w].d[b - 1] + u * (W[w].d[b] - W[w].d[b - 1]);
            if (W[w].cross && cq > W[w].at0 - .3f && cq < W[w].at1 + .3f) continue;
            if (std::none_of(q.cross.begin(), q.cross.end(), [&](const Path::Cross &z) { return std::fabs(z.s - cs) < 1.2f; }))
              q.cross.push_back({(int)w, cs, cq});
          }
  for (auto &w : W) w.by.clear();
  for (size_t i = 0; i < P.size(); ++i)
    for (size_t k = 0; k < P[i].cross.size(); ++k) W[P[i].cross[k].c].by.push_back({(int)i, (int)k});
  for (size_t i = 0; i < P.size(); ++i)
    if (P[i].kind == 't')
      for (int o : P[P[i].from].next)
        if (o != (int)i && P[o].kind == 't') {
          float e = 0, s = 0;
          for (; s < P[i].len; s += .5f) {
            V3 a = at(P[i], s);
            project(P[o], a.x, a.y, &e);
            if (e > 2.1f) break;
          }
          P[i].sib.push_back({o, s});
        }
  // what comes towards a turn from behind, out to 70 m
  std::vector<std::vector<int>> back(P.size());
  for (size_t i = 0; i < P.size(); ++i)
    for (int n_ : P[i].next) back[n_].push_back((int)i);
  for (size_t i = 0; i < P.size(); ++i)
    if (P[i].kind == 't' || P[i].kind == 'k') {
      std::vector<std::pair<int, float>> q;
      for (int b : back[i]) q.push_back({b, 0.f});
      for (size_t k = 0; k < q.size() && q.size() < 40; ++k) {
        float d = q[k].second + P[q[k].first].len;
        if (d < 70)
          for (int b : back[q[k].first]) q.push_back({b, d});
      }
      P[i].up = q;
    }
  if (auto a = j.get("stops"))
    for (auto &x : a->a) {
      int l = look(idP, int(x.num("lane", -1)));
      if (l >= 0) P[l].stops.push_back({float(x.num("at", 0)), x.str("kind") == "cable"});
    }
  for (auto &q : P) std::sort(q.stops.begin(), q.stops.end());
  SP.clear();
  spW.assign(W.size(), {});
  if (auto a = j.get("spots"))
    for (auto &x : a->a) {
      Spot o;
      std::string k = x.str("k");
      o.k = k == "door" ? 'd' : k == "window" ? 'w' : k == "bus" ? 'b' : 's';
      o.walk = look(idW, int(x.num("walk", -1)));
      if (o.walk < 0) continue;
      o.at = float(x.num("at", 0));
      o.x = float(x.num("x", 0));
      o.y = float(x.num("y", 0));
      o.z = float(x.num("z", 0));
      o.yaw = float(x.num("yaw", 0));
      o.q = float(x.num("q", 0));
      o.s = float(x.num("s", 0));
      o.cap = int(x.num("cap", 99));
      if (o.k == 'b') o.lane = look(idP, int(x.num("lane", -1)));
      spW[o.walk].push_back(int(SP.size()));
      SP.push_back(o);
    }
  if (auto a = j.get("routes"))
    for (auto &x : a->a) {
      Route r_;
      r_.name = x.str("route");
      for (auto &v : x.get("lanes")->a) r_.lanes.push_back(look(idP, int(v.d)));
      if (!r_.lanes.empty() && std::find(r_.lanes.begin(), r_.lanes.end(), -1) == r_.lanes.end()) RT.push_back(r_);
    }
  in.clear();
  inSum = 0;
  for (size_t i = 0; i < P.size(); ++i)
    if (P[i].edgeIn && P[i].kind == 'c' && P[i].len > 12) {
      in.push_back((int)i);
      P[i].weight = P[i].v > 10 ? 1.6f : P[i].v > 7 ? 1.f : .25f;
      inSum += P[i].weight;
    }
  float x1 = -1e9f, y1 = -1e9f;
  gx = gy = 1e9f;
  for (auto &w : W)
    for (auto &p : w.p) {
      gx = std::min(gx, p.x);
      gy = std::min(gy, p.y);
      x1 = std::max(x1, p.x);
      y1 = std::max(y1, p.y);
    }
  gx -= 4;
  gy -= 4;
  gnx = int((x1 - gx) / 4) + 3;
  gny = int((y1 - gy) / 4) + 3;
  grid.assign(size_t(std::max(1, gnx * gny)), {});
  return true;
}

int SFTraffic::SignalState(int i, int ax) const {
  if (i < 0 || i >= (int)S.size() || ax < 0 || ax > 2) return 2;
  const Signal &g = S[size_t(i)];
  double u = std::fmod(T + g.off, g.cycle);
  return u >= g.g[ax][0] && u < g.g[ax][1] ? 2 : u >= g.g[ax][1] && u < g.g[ax][1] + g.yellow ? 1 : 0;
}
int SFTraffic::sigState(const Path &q) const { return q.stop == 's' && q.sig >= 0 ? SignalState(q.sig, q.ax) : 2; }
int SFTraffic::walkNow(int i, float *left) const {
  const Walk &w = W[size_t(i)];
  if (left) *left = 0;
  if (w.sig < 0) return 1;
  const Signal &g = S[size_t(w.sig)];
  double u = std::fmod(T + g.off, g.cycle);
  if (u < w.w0) u += g.cycle;
  if (u >= w.w0 && u < w.w1) {
    if (left) *left = float(w.g1 - u);
    return 1;
  }
  if (u >= w.w1 && u < w.g1) {
    if (left) *left = float(w.g1 - u);
    return 2;
  }
  return 0;
}
int SFTraffic::WalkState(int c) const { return c < 0 || firstCross + c >= (int)W.size() ? 0 : walkNow(firstCross + c, nullptr); }
float SFTraffic::WalkLeft(int c) const {
  float l = 0;
  if (c >= 0 && firstCross + c < (int)W.size()) walkNow(firstCross + c, &l);
  return l;
}

// ---------- cars
bool SFTraffic::where(const Car &y, int o, float &s) const {
  if (y.path == o)
    s = y.s;
  else if (y.turn == o)
    s = y.s - P[y.path].len;
  else if (y.prev == o && y.s < y.len / 2 + .3f)
    s = P[o].len + y.s;
  else
    return false;
  return true;
}
SFTraffic::V3 SFTraffic::along(const Car &c, float ds) const {
  float s = c.s + ds;
  int p = c.path;
  if (s < 0 && c.prev >= 0) {
    s += P[c.prev].len;
    p = c.prev;
    if (s < 0 && c.prev2 >= 0) {
      s += P[c.prev2].len;
      p = c.prev2;
    }
  } else if (s > P[p].len) {
    int n = c.turn;
    if (P[p].kind == 't') n = P[p].next.empty() ? -1 : P[p].next[0];
    if (n >= 0) {
      s -= P[p].len;
      p = n;
      if (s > P[p].len && P[p].kind == 't' && !P[p].next.empty()) {
        s -= P[p].len;
        p = P[p].next[0];
      }
    }
  }
  const Path &q = P[p];
  if (s > q.len) {
    V3 a = at(q, q.len - .5f), b = at(q, q.len);
    float k = (s - q.len) / .5f;
    return {b.x + (b.x - a.x) * k, b.y + (b.y - a.y) * k, b.z + (b.z - a.z) * k};
  }
  return at(q, s);
}
int SFTraffic::choose(const Path &l, const Car &c) {
  if (l.next.empty()) return -1;
  if (c.kind == 1 && c.route >= 0) {
    auto &r = RT[c.route].lanes;
    if (c.leg + 1 < (int)r.size())
      for (int n : l.next)
        if (n == r[c.leg + 1]) return n;
  }
  if (c.kind == 2)
    for (int n : l.next)
      if (P[n].line == c.line) return n;
  float w = 0;
  auto g = [&](int n) {
    const Path &t = P[n];
    if (t.kind != 't') return 1.f;
    for (size_t k = 0; k + 1 < t.closed.size(); k += 2)
      if (hour >= t.closed[k] && hour < t.closed[k + 1]) return 0.f;
    const Path &o = P[t.to];
    if (o.kind == 'b' && c.kind == 0) return 0.f;
    return (t.m == 'S' ? 1.f : t.m == 'R' ? .26f : .2f) * (o.v < 6 ? .12f : 1.f);
  };
  for (int n : l.next) w += g(n);
  if (w <= 0) return l.next[0];
  float r = rnd() * w;
  for (int n : l.next) {
    r -= g(n);
    if (r <= 0 && g(n) > 0) return n;
  }
  return l.next[0];
}
void SFTraffic::plan(Car &c) {
  const Path &q = P[c.path];
  c.turn = q.kind == 't' ? (q.next.empty() ? -1 : q.next[0]) : choose(q, c);
}
bool SFTraffic::spawn(int i, bool first) {
  Car &c = C[i];
  int k = c.kind;
  for (int tr = 0; tr < (first ? 60 : 8); ++tr) {
    int p = -1;
    float s = 0;
    int leg = 0, rt = -1;
    if (k == 1) {
      rt = c.route >= 0 && !first ? c.route : int(rnd() * RT.size());
      auto &l = RT[rt].lanes;
      leg = first ? int(rnd() * l.size()) : 0;
      p = l[leg];
      if (P[p].kind == 't') continue;
    } else if (k == 2) {
      std::vector<int> e;
      for (size_t n = 0; n < P.size(); ++n)
        if (P[n].kind == 'k' && (first || P[n].edgeIn)) e.push_back((int)n);
      if (e.empty()) return false;
      p = e[size_t(rnd() * e.size()) % e.size()];
    } else if (first) {
      p = int(rnd() * P.size());
      if (P[p].kind != 'c' || (P[p].v < 6 && rnd() > .15f)) continue;
    } else {
      float r = rnd() * inSum;
      for (int n : in) {
        p = n;
        if ((r -= P[n].weight) <= 0) break;
      }
    }
    const Path &q = P[p];
    if (q.len < c.len + 4) continue;
    s = first ? c.len / 2 + 1 + rnd() * (q.len - c.len - 3) : c.len / 2 + .5f;
    V3 a = at(q, s);
    if (!first && seen(a.x, a.y)) continue;
    bool ok = true;
    std::vector<int> L = {p};
    for (int o : q.share) L.push_back(o);
    for (int o : L) {
      float e;
      float t = project(P[o], a.x, a.y, &e);
      if (e < 2)
        for (auto &z : occ[o])
          if (std::fabs(z.s - t) < z.h + c.len / 2 + (first ? 2.5f : 5.f)) {
            ok = false;
            break;
          }
    }
    if (!ok) continue;
    float len = c.len, vm = c.vmax;
    c = Car();
    c.line = q.line;
    c.kind = k;
    c.len = len;
    c.vmax = vm;
    c.path = p;
    c.s = s;
    c.v = first ? 0 : std::min(q.v, 6.f);
    c.on = true;
    c.route = rt;
    c.leg = leg;
    c.cool = 3 + rnd() * 8;
    c.aMax = k ? 1.1f : 1.3f + rnd() * .8f;
    c.gap = k ? 1.6f : .9f + rnd() * .7f;
    c.order = orders++;
    if (k == 2) claims[p].push_back(i);
    if (c.line == 3) c.line = rnd() < .5f ? 0 : 1;
    plan(c);
    occ[p].push_back({s, len / 2, c.v, i});
    V3 b = at(q, s + 1);
    c.yaw = std::atan2(b.y - a.y, b.x - a.x);
    ++stats.entered;
    return true;
  }
  return false;
}
void SFTraffic::Start(int cars, int walkers, unsigned seed) {
  rs = 0x9E3779B97F4A7C15ull ^ (uint64_t(seed) * 2654435761ull + 1);
  T = rnd() * 600;
  stats = Stats();
  orders = 1;
  occ.assign(P.size(), {});
  claims.assign(P.size(), {});
  onW.assign(W.size(), {});
  C.clear();
  M.clear();
  int nb = RT.empty() ? 0 : std::max(1, cars / 22), nk = 0;
  for (auto &q : P)
    if (q.kind == 'k' && q.edgeIn) nk += 3;
  for (int i = 0; i < cars + nk; ++i) {
    Car c;
    c.kind = i < nb ? 1 : i >= cars ? 2 : 0;
    c.len = c.kind == 1 ? 12.2f : c.kind == 2 ? 8.4f : 4.2f + rnd() * .9f;
    c.vmax = c.kind ? 1 : .88f + rnd() * .28f;
    C.push_back(c);
    spawn(i, true);
  }
  M.resize(size_t(walkers));
  for (int i = 0; i < walkers; ++i) wspawn(i, true);
  for (auto &o : SP) o.n = 0;
  for (int i = 0; i < walkers && !SP.empty(); ++i)
    if (M[i].on && M[i].lead < 0 && rnd() < .24f) {
      float r = rnd();
      char k = r < .5f ? 'd' : r < .72f ? 'b' : r < .88f ? 's' : 'w';
      for (int t = 0; t < 400; ++t) {
        int o = int(rnd() * SP.size());
        if (SP[o].k != k || rnd() > SP[o].q) continue;
        begin(i, o, true);
        break;
      }
    }
  for (int i = 0, b = 0; i < walkers && !SP.empty() && b < nb * 4; ++i) // and some ride
    if (M[i].on && M[i].lead < 0 && !M[i].ph && i % 7 == 0) {
      Man &m = M[i];
      m.ph = 5;
      m.bus = b++ % nb;
      m.hid = m.off = true;
      m.stay = rnd() * 60;
      V3 a = on(W[m.w].p, W[m.w].d, m.s);
      m.x = a.x;
      m.y = a.y;
      m.z = a.z;
    }
  out.assign(C.size(), SFCar());
  wout.assign(M.size(), SFWalker());
  Step(0);
}

// the nearest thing ahead on the way: distance from our middle to its tail less our half length
float SFTraffic::ahead(int i, Car &c, float &lv) {
  float best = 1e9f;
  lv = 0;
  float base = -c.s;
  int p = c.path;
  const float look = 55;
  auto scan = [&](int p_, float b) {
    for (auto &z : occ[p_])
      if (z.car != i) {
        float d = b + z.s;
        if (d > .05f || (d > -.5f && std::fabs(d) <= .05f && z.car < i)) {
          float g = d - z.h - c.len / 2;
          if (g < best) {
            best = g;
            lv = z.v;
          }
        }
      }
  };
  scan(p, base);
  if (c.sideT > c.sideD * .3f && c.sideFrom >= 0)
    for (auto &z : occ[c.sideFrom])
      if (z.car != i) {
        float d = z.s - (c.s + c.sideS), g = d - z.h - c.len / 2;
        if (d > 0 && g < 8 && g < best) {
          best = std::max(g, .3f);
          lv = z.v;
        }
      }
  base += P[p].len;
  int n = c.turn;
  int k = 0;
  while (n >= 0 && base < look && k++ < 8) {
    scan(n, base);
    base += P[n].len;
    const Path &q = P[n];
    n = q.kind == 't' || q.next.size() == 1 ? (q.next.empty() ? -1 : q.next[0]) : -1;
  }
  return best;
}
// a walker on or stepping onto the crossing in front: the car stops before it. Returns how far along the turn to stop, or a large number
float SFTraffic::crossing(const Path &t, float s, const Car &c, float front) const {
  for (auto &x : t.cross) {
    if (front > x.s - .4f) continue;
    const Walk &w = W[x.c];
    for (int m : onW[x.c]) {
      const Man &a = M[m];
      if (w.cross && !a.road && x.q > w.at0 - .3f && x.q < w.at1 + .3f) continue;
      float d = (x.q - a.s) * a.dir; /*metres until the walker is in our way*/
      if (a.v < .15f && std::fabs(d) > 1.35f) continue;
      if (d > -1.9f && d < 1.7f + a.v0 * 2.6f) return x.s - 2.1f;
    }
  }
  (void)s;
  (void)c;
  return 1e9f;
}
bool SFTraffic::mayGo(int i, Car &c, float d, bool red) {
  const Path &t = P[c.turn];
  const Path &l = P[c.path];
  if (t.kind != 't' && t.kind != 'k') { return true; }
  float arr = (d + .1f) / std::max(2.f, c.v);
  // room behind the junction
  int to = t.kind == 't' ? t.to : c.turn;
  {
    float need = c.len + 2.2f;
    for (auto &z : occ[to])
      if (z.car != i && z.s - z.h < need && z.v < 2.5f && (t.kind == 't' || z.s - z.h < need)) {
        if (t.kind == 'k' && l.stop != 's') break;
        c.why = "no room ahead";
        return false;
      }
    int in_ = 0;
    for (int o : claims[c.turn])
      if (o != i) ++in_;
    if (in_) {
      float tail = 1e9f;
      for (auto &z : occ[to]) tail = std::min(tail, z.s - z.h);
      if (tail < need + 6.5f * in_ && t.len < 30) {
        c.why = "no room ahead";
        return false;
      }
    }
  }
  for (auto &m : t.meet) {
    for (int o : claims[m.o]) {
      if (o == i) continue;
      const Car &y = C[o];
      float ys;
      if (!where(y, m.o, ys)) continue;
      float rear = ys - y.len / 2;
      if (rear > m.b1) continue;
      if (P[m.o].kind == 'k' && ys + y.len / 2 < m.b0 - 5) continue;
      float clear = y.dwell > 1 || (y.v < .4f && P[m.o].kind == 'k') ? 99 : (m.b1 - rear) / std::max(1.5f, y.v);
      if (clear + .3f > arr + m.a0 / std::max(3.f, c.v)) {
        c.why = "someone in the junction";
        return false;
      }
    }
  }
  auto wait4 = [&](int y, const Path::Meet *m) {
    float mine = (d + m->a1 + c.len / 2);
    float tm = c.v > 3 ? mine / std::max(3.5f, c.v) : std::sqrt(2 * mine / 1.7f) + .3f;
    for (auto &u : P[y].up) {
      for (auto &z : occ[u.first]) {
        if (z.car == i) continue;
        const Car &o = C[z.car];
        if (u.second == 0 && o.turn != y) continue;
        if (o.path != u.first) continue;
        float dy = u.second + P[u.first].len - o.s - o.len / 2;
        const Path &ul = P[u.first];
        if (ul.stop == 's' && sigState(ul) != 2 && dy > 2) continue;
        if (o.v < .6f && !o.claim) {
          if (dy > 7 || c.waited > 2.5f || o.dwell > 0) continue;
        }
        float ty = (dy + m->b0) / std::max(3.f, o.v + 1);
        if (ty < tm + .9f) return true;
      }
    }
    if (P[y].kind == 'k')
      for (auto &z : occ[y]) {
        const Car &o = C[z.car];
        if (z.car == i || o.path != y || o.s - o.len / 2 > m->b1) continue;
        float dy = m->b0 - o.s - o.len / 2;
        if (o.dwell > 1 && dy > 2) continue;
        if (dy / std::max(2.f, o.v + 1) < tm + 1.2f) return true;
      }
    return false;
  };
  // the tail of a long bus swings out as it turns: nobody starts beside it
  if (l.kind != 'k')
    for (int nb : {l.left, l.right})
      if (nb >= 0)
        for (auto &z : occ[nb]) {
          const Car &o = C[z.car];
          if (z.car == i) continue;
          if (c.kind == 1 && t.m != 'S' && z.s + z.h > l.len - 9 && o.path == nb && c.waited < 40) {
            c.why = "cars beside";
            return false;
          }
          int ot = P[o.path].kind == 't' ? o.path : o.turn;
          if (ot < 0 || P[ot].kind != 't' || P[ot].from != nb || !o.claim) continue;
          if ((o.kind == 1 && P[ot].m != 'S' && t.kind == 't') || (c.kind == 1 && t.m != 'S' && z.s + z.h > l.len - 9)) {
            c.why = "beside a turning bus";
            return false;
          }
        }
  bool flash = !red && l.stop == 's' && sigState(l) == 1;
  for (auto &m : t.meet) {
    bool y = std::find(t.yield.begin(), t.yield.end(), m.o) != t.yield.end() || red;
    if (!y && t.kind == 't' && P[m.o].kind == 'k' && (l.stop != 's' || t.m != 'S')) y = true;
    if (y && !flash && wait4(m.o, &m)) {
      c.why = "giving way";
      return false;
    }
  }
  if (t.kind == 't' && t.junction >= 0 && J[t.junction].type == 'a') {
    for (int q : J[t.junction].lanes) {
      if (q < 0 || q == c.path) continue;
      for (auto &z : occ[q]) {
        const Car &o = C[z.car];
        if (o.path != q || o.arrive < 0 || o.stopDone != q || o.claim || o.arrive >= c.arrive || o.turn < 0) continue;
        for (auto &m : t.meet)
          if (m.o == o.turn && o.waited < 20) {
            c.why = "their turn first";
            return false;
          }
      }
    }
  }
  if (red)
    for (auto &x : t.cross)
      for (int m : onW[x.c])
        if (M[m].road || M[m].wait) {
          c.why = "people crossing";
          return false;
        }
  return true;
}

void SFTraffic::drive(int i, float dt) {
  Car &c = C[i];
  const Path *q = &P[c.path];
  float lv, g = ahead(i, c, lv), front = c.s + c.len / 2;
  float v0 = q->v * c.vmax;
  if (c.kind == 2) v0 = q->v;
  const float b = 2.3f;
  c.why = "driving";
  float lim = 1e9f; /* distance to a place to stop at */
  auto stopAt = [&](float d) { lim = std::min(lim, d); };
  auto slow = [&](float d, float v) { v0 = std::min(v0, std::sqrt(v * v + 2 * 1.6f * std::max(0.f, d))); };
  bool toWait = false;
  // inside a junction, or with the nose in it: whoever came first clears first; a cable car also waits for anyone already on its track
  auto inside = [&](const Path &t, float fr_) {
    for (auto &m : t.meet) {
      if (fr_ > m.a0 + .3f || m.a0 - fr_ > 45) continue;
      for (int o : claims[m.o]) {
        float ys;
        if (o == i) continue;
        const Car &y = C[o];
        if (!where(y, m.o, ys)) continue;
        const float yf = ys + y.len / 2;
        if (ys - y.len / 2 > m.b1) continue;
        const bool in_ = yf > m.b0 - .3f;
        if (y.path != m.o && y.turn == m.o && !y.claim && !in_) continue;
        if (!in_) {
          if (t.kind == 'k' && P[m.o].kind != 'k') continue;
          if (y.order > c.order || (P[m.o].kind == 'k' && yf < m.b0 - 14)) continue;
        } else if (y.order > c.order && fr_ > m.a0 - .6f && P[m.o].kind != 'k' && t.kind != 'k' && y.v > .3f)
          continue;
        stopAt(m.a0 - .9f - fr_);
        c.why = "letting one pass";
      }
    }
    float x = crossing(t, 0, c, fr_);
    if (x - fr_ < 40 && x < 1e8f) {
      stopAt(x - fr_);
      c.why = "people crossing";
    }
  };
  if (q->kind != 'c' && q->kind != 'b') inside(*q, front);
  if (c.claim && c.turn >= 0 && q->kind != 't') inside(P[c.turn], front - q->len);
  if (q->kind != 't') {
    float d = q->at - front;
    if (c.turn >= 0) {
      const Path &t = P[c.turn];
      if (t.kind == 't') slow(q->len - c.s, t.v * c.vmax);
      int st = sigState(*q);
      bool red = false, go = true;
      float stopD = c.v * c.v / (2 * 2.6f) + 2.2f;
      if (!c.claim) {
        if (q->stop == 's') {
          if (st == 0) {
            go = false;
            c.why = "red light";
            if (t.kind == 't' && t.onred && c.stood > .9f && d < 2.2f) {
              red = true;
              go = true;
            }
          } else if (st == 1) {
            go = d < c.v * c.v / (2 * 3.2f);
            if (!go && t.kind == 't' && t.m == 'L' && c.waited > 5 && d < 3) { go = true; }
            if (!go) c.why = "yellow light";
          }
        } else if (q->stop == 't') {
          if (c.stopDone != c.path) {
            go = false;
            c.why = "stop sign";
            if (d < 1.6f && c.v < .25f && c.stood > .5f) {
              c.stopDone = c.path;
              c.arrive = T;
            }
          }
        }
        if (go && (d < stopD + 1.5f || d < 4)) {
          go = mayGo(i, c, d, red);
          if (go && (d < stopD || d < 2.5f)) {
            c.claim = true;
            c.order = orders++;
            claims[c.turn].push_back(i);
            c.waited = 0;
            if (q->stop == 's' && st == 0 && !red) ++stats.redRun;
          }
        }
        if (!go) {
          stopAt(d - .35f);
          toWait = true;
        }
      }
      if (t.kind == 't' || t.kind == 'k') {
        float x = crossing(t, 0, c, front - q->len);
        if (x < 1e8f && (c.claim || go)) {
          float ds = std::min(x, 1e8f) + q->len - front;
          if (ds < 30) {
            stopAt(std::max(ds, d - .35f > 0 && x < 1.f ? d - .35f : ds));
            c.why = "people crossing";
          }
        }
      }
    }
    for (auto &s : q->stops)
      if ((s.second && c.kind == 2) || (!s.second && c.kind == 1)) {
        float ds = s.first - front;
        if (ds > -.8f && ds < 40 && c.cool <= 0) {
          stopAt(ds);
          if (ds < 1.6f && c.v < .2f && c.dwell <= 0) c.dwell = c.kind == 2 ? 9 + rnd() * 9 : 8 + rnd() * 14;
        }
      }
    if (c.dwell > 0) {
      c.dwell -= dt;
      stopAt(0);
      c.why = "at a stop";
      if (c.dwell <= 0) c.cool = 9;
    }
  }
  if (c.sideT > 0 && c.kind != 2) {}
  // the player in the way
  if (pOn) {
    float ex = px - out[i].x, ey = py - out[i].y;
    if (ex * ex + ey * ey < 1600) {
      float r = c.v * c.v / (2 * 3.5f) + c.len / 2 + 5;
      for (float d = 0; d < r; d += .8f) {
        V3 a = along(c, d);
        if (hyp(a.x - px, a.y - py) < 1.55f + (c.kind ? .35f : 0)) {
          stopAt(std::max(-.5f, d - c.len / 2 - 1.4f));
          c.why = "someone in the road";
          break;
        }
      }
    }
  }
  // anyone standing or walking in the way of a turn
  if (q->kind == 't' || c.claim) {
    float r = c.v * c.v / (2 * 3.f) + c.len / 2 + 2.2f;
    bool hit = false;
    for (float d = c.len / 2 - .5f; d < r && !hit; d += .9f) {
      V3 a = along(c, d);
      int cx = int((a.x - gx) / 4), cy = int((a.y - gy) / 4);
      for (int u = cx - 1; u < cx + 2 && !hit; ++u)
        for (int v = cy - 1; v < cy + 2 && !hit; ++v) {
          if (u < 0 || v < 0 || u >= gnx || v >= gny) continue;
          for (int m : grid[size_t(v * gnx + u)]) {
            const Man &w = M[m];
            if (hyp(w.x - a.x, w.y - a.y) > 1.3f || std::fabs(wout[m].z - a.z) > 2.5f ||
                (w.v < .15f && c.stood > 2.5f && (hyp(w.x - a.x, w.y - a.y) > 1.02f || c.stood > 9)))
              continue;
            hit = true;
            stopAt(std::max(-.3f, d - c.len / 2 - .9f));
            c.why = "people crossing";
            break;
          }
        }
    }
  }
  // speed: smooth following, hard braking only when it must be
  float a = c.aMax * (1 - std::pow(c.v / std::max(.3f, v0), 4.f));
  if (c.v > v0) a = std::max(-b, (v0 - c.v) * 1.2f);
  auto follow = [&](float gap, float ov, float s0) {
    float want = s0 + std::max(0.f, c.v * c.gap + c.v * (c.v - ov) / (2 * std::sqrt(c.aMax * b)));
    float z = want / std::max(.12f, gap);
    return c.aMax * (1 - std::pow(c.v / std::max(.3f, v0), 4.f) - z * z);
  };
  if (g < 1e8f) {
    a = std::min(a, follow(g, lv, 1.9f));
    if (g < .3f) a = -7;
  }
  if (lim < 1e8f) {
    float d = std::max(.01f, lim);
    if (c.v * c.v / (2 * d) > 1.1f)
      a = std::min(a, -c.v * c.v / (2 * d) * 1.06f);
    else if (d < c.v * 1.0f + .6f)
      a = std::min(a, (std::sqrt(2 * 1.1f * d) - c.v) * 2.5f);
    if (lim <= .02f) a = std::min(a, -4.f);
  }
  a = clampT(a, -7.5f, c.aMax);
  c.acc += (a - c.acc) * std::min(1.f, dt * (a < c.acc ? 9.f : 4.f));
  if (a < -3) c.acc = a;
  c.v = std::max(0.f, c.v + c.acc * dt);
  if (c.v < .04f && a < .05f) {
    c.v = 0;
    if (c.acc < 0) c.acc = 0;
  }
  float ds = c.v * dt;
  if (g < 1e8f) ds = std::min(ds, std::max(0.f, g - .15f));
  if (lim < 1e8f) ds = std::min(ds, std::max(0.f, lim));
  if (ds < c.v * dt - 1e-4f && dt > 0) c.v = ds / dt;
  c.s += ds;
  stats.dist += ds;
  c.cool -= dt;
  c.stood = c.v < .15f ? c.stood + dt : 0;
  c.waited = c.v < .5f ? c.waited + dt : std::max(0.f, c.waited - dt * 2);
  (void)toWait;
  while (c.s > q->len) {
    if (c.turn < 0 || (q->edgeOut && q->next.empty())) {
      if (q->edgeOut) {
        c.on = false;
        ++stats.left;
      } else
        c.s = q->len;
      break;
    }
    c.s -= q->len;
    int n = c.turn;
    if (q->kind == 't' || q->kind == 'k') c.claim = false;
    if (q->kind == 'k') {
      auto &k = claims[n];
      if (std::find(k.begin(), k.end(), i) == k.end()) k.push_back(i);
    }
    if (c.kind == 1 && c.route >= 0 && c.leg + 1 < (int)RT[c.route].lanes.size() && RT[c.route].lanes[c.leg + 1] == n) ++c.leg;
    c.prev2 = c.prev;
    c.prev = c.path;
    c.path = n;
    c.arrive = -1;
    c.stopDone = -1;
    q = &P[n];
    plan(c);
    if (q->kind != 't') { c.cool = std::max(c.cool, c.kind ? 0.f : 2.f); }
  }
}

void SFTraffic::release(int i) {
  Car &c = C[i];
  for (int k = 0; k < 2; ++k) {
    int o = k ? c.prev2 : c.prev;
    if (o < 0 || (!k && c.s < c.len / 2 + .3f) || o == c.path) continue;
    auto &u = claims[o];
    u.erase(std::remove(u.begin(), u.end(), i), u.end());
  }
}
// changing lanes: to keep a route, or because the next lane moves better
void SFTraffic::lanes(int i, float dt) {
  Car &c = C[i];
  if (c.sideT > 0) {
    c.sideT -= dt;
    return;
  }
  if (c.kind == 2 || !c.on) return;
  const Path &q = P[c.path];
  if (q.kind == 't' || c.claim || c.dwell > 0) return;
  int want = -1;
  bool must = false;
  if (c.kind == 1 && c.route >= 0) {
    auto &r = RT[c.route].lanes;
    if (c.leg + 1 < (int)r.size() && (r[c.leg + 1] == q.left || r[c.leg + 1] == q.right)) {
      want = r[c.leg + 1];
      must = true;
    } else
      return;
  } else {
    if (c.cool > 0 || q.len - c.s < 32 || c.s < 8 || c.v < 2.5f) return;
    c.cool = 2.5f + rnd() * 3;
    float lv, g = ahead(i, c, lv);
    if (g < 3.5f + c.v * .9f) return;
    if (!(g < 22 && lv < q.v * .55f) && rnd() > .03f) return;
    want = rnd() < .5f ? q.left : q.right;
    if (want < 0) want = want == q.left ? q.right : q.left;
    if (want < 0 || P[want].kind != 'c') return;
  }
  const Path &o = P[want];
  V3 a = at(q, c.s);
  float e;
  float s = project(o, a.x, a.y, &e);
  if (e > 5.5f || s < c.len / 2 || s > o.len - c.len / 2 - (must ? .5f : 20)) {
    if (!must) return;
    if (s > o.len - c.len / 2 - .5f) s = o.len - c.len / 2 - .5f;
  }
  for (auto &z : occ[want]) {
    float d = z.s - s;
    float need = z.h + c.len / 2 + (d > 0 ? 2.f + std::max(0.f, c.v - z.v) * 1.5f : 1.8f + std::max(0.f, z.v - c.v) * 2.2f + (must ? 0 : z.v * .5f));
    if (std::fabs(d) < need) {
      if (must && q.len - c.s < 20) c.why = "waiting to change lanes";
      return;
    }
  }
  V3 b = at(o, s), b2 = at(o, s + .5f);
  float tx = (b2.x - b.x) / .5f, ty = (b2.y - b.y) / .5f;
  c.side = (a.x - b.x) * -ty + (a.y - b.y) * tx;
  c.sideD = c.sideT = must ? 4.f : 3.2f;
  c.sideFrom = c.path;
  c.sideS = c.s - s;
  c.path = want;
  c.s = s;
  c.prev = c.prev2 = -1;
  if (must) ++c.leg;
  c.cool = 6;
  c.arrive = -1;
  c.stopDone = -1;
  plan(c);
  occ[want].push_back({s, c.len / 2, c.v, i});
}

// ---------- walkers
void SFTraffic::wspawn(int i, bool first) {
  Man &m = M[i];
  (void)first;
  for (int k = 0; k < 40; ++k) {
    int w = int(rnd() * W.size());
    if (W[w].cross || W[w].len < 8) continue;
    m = Man();
    m.w = w;
    m.s = 2 + rnd() * (W[w].len - 4);
    m.dir = rnd() < .5f ? 1 : -1;
    break;
  }
  if (m.w < 0) return;
  m.person = i;
  m.v0 = clampT(1.33f + (rnd() + rnd() + rnd() - 1.5f) * .34f, .8f, 1.75f);
  m.v = m.v0;
  m.latH = (rnd() - .35f) * .8f;
  m.lat = m.latT = m.latH * W[m.w].w * .5f;
  m.on = true;
  m.next = -1;
  if (i > 0 && rnd() < .24f && M[i - 1].lead < 0 && M[i - 1].on) {
    m = M[i - 1];
    m.person = i;
    m.lead = i - 1;
    m.back = rnd() * .25f;
    m.latH = M[i - 1].latH < 0 ? M[i - 1].latH + .62f / std::max(.6f, W[m.w].w * .5f) : M[i - 1].latH - .62f / std::max(.6f, W[m.w].w * .5f);
  }
}
// ---------- errands: doors, windows, bus stops, benches
void SFTraffic::offW(int i) {
  Man &m = M[i];
  if (m.off) return;
  auto &u = onW[m.w];
  u.erase(std::remove(u.begin(), u.end(), i), u.end());
  m.off = true;
}
void SFTraffic::backW(int i) {
  Man &m = M[i];
  if (!m.off) return;
  onW[m.w].push_back(i);
  m.off = false;
}
void SFTraffic::begin(int i, int k, bool there) {
  Man &m = M[i];
  Spot &o = SP[k];
  if (o.n >= o.cap) return;
  if (there) {
    m.w = o.walk;
    m.s = o.at;
    m.lat = m.latT = m.latH * W[m.w].w * .5f;
    m.next = -1;
    m.off = true; /*the lists are filled after this*/
  } else
    offW(i);
  m.spot = k;
  m.slot = o.n++;
  m.ph = 1;
  m.went = 0;
  m.hold = 0;
  m.road = m.wait = false;
  float off = m.slot ? float((m.slot + 1) / 2) * (m.slot & 1 ? 1.f : -1.f) : 0;
  off *= o.k == 's' ? .9f : .68f;
  if (o.k == 's') off += .42f;
  if (o.k == 'd') off = 0;
  m.tx = o.x - std::sin(o.yaw) * off;
  m.ty = o.y + std::cos(o.yaw) * off;
  m.tz = o.z;
  m.stay = o.k == 'd' ? 25 + rnd() * rnd() * 300 : o.k == 'w' ? 5 + rnd() * 14 : o.k == 'b' ? 90 + rnd() * 150 : 50 + rnd() * 160;
  if (there) {
    m.x = m.tx;
    m.y = m.ty;
    m.z = m.tz;
    m.yaw = o.yaw;
    m.v = 0;
    m.ph = 2;
    m.stay *= rnd();
    m.hid = o.k == 'd';
  }
}
bool SFTraffic::busDoor(int car, int door, float &x, float &y) const {
  const Car &c = C[car];
  if (!c.on || c.kind != 1 || size_t(car) >= out.size()) return false;
  const SFCar &o = out[car];
  float u = door ? -.6f : o.length / 2 - 1.3f, v = -1.75f, a = std::cos(o.yaw), b = std::sin(o.yaw);
  x = o.x + a * u - b * v;
  y = o.y + b * u + a * v;
  return true;
}
// a bus that stands at its stop: those who wait get on, a few who ride get off
void SFTraffic::riders() {
  for (size_t k = 0; k < SP.size(); ++k) {
    Spot &o = SP[k];
    if (o.k != 'b' || o.lane < 0) continue;
    for (auto &z : occ[o.lane]) {
      Car &c = C[z.car];
      if (c.kind != 1 || c.path != o.lane || c.dwell < 4 || c.v > .1f || std::fabs(c.s - o.s) > 8) continue;
      int n = 0;
      for (size_t i = 0; i < M.size(); ++i) {
        Man &m = M[i];
        if (!m.on || m.lead >= 0) continue;
        if (m.ph == 2 && m.spot == int(k)) {
          m.ph = 4;
          m.bus = z.car;
          m.went = -.5f * float(n++);
        } else if (m.ph == 5 && m.bus == z.car && m.stay < 0 && c.dwell > 5.5f && rnd() < .02f) { // gets off at the back door
          float x, y;
          if (!busDoor(z.car, 1, x, y)) continue;
          ++stats.gotOff;
          m.hid = false;
          m.x = x;
          m.y = y;
          m.z = o.z;
          m.yaw = out[z.car].yaw - 1.57f;
          m.w = o.walk;
          m.s = o.at;
          m.dir = rnd() < .5f ? 1 : -1;
          m.next = -1;
          m.lat = m.latT = m.latH * W[m.w].w * .5f;
          m.ph = 3;
          m.went = 0;
          m.bus = -1;
        }
      }
    }
  }
}
bool SFTraffic::errand(int i, float dt) {
  Man &m = M[i];
  if (!m.ph) return false;
  Spot *o = m.spot >= 0 ? &SP[m.spot] : nullptr;
  m.act = 0;
  auto leave = [&]() {
    if (o) --o->n;
    o = nullptr;
    m.spot = -1;
    m.ph = 3;
    m.went = 0;
    m.hid = false;
    if (rnd() < .35f) m.dir = -m.dir;
    m.next = -1;
  };
  auto go = [&](float x, float y, float v0) { // turns toward the place, then walks; true once there
    float dx = x - m.x, dy = y - m.y, d = hyp(dx, dy), f = 1;
    m.went += dt;
    if (d < .12f) return true;
    float h = std::atan2(dy, dx), dh = wrap(h - m.yaw);
    m.yaw = wrap(m.yaw + clampT(dh, -3.4f * dt, 3.4f * dt));
    int cx = int((m.x - gx) / 4), cy = int((m.y - gy) / 4);
    for (int a = -1; a < 2; ++a)
      for (int b = -1; b < 2; ++b) {
        int u = cx + a, v = cy + b;
        if (u < 0 || v < 0 || u >= gnx || v >= gny) continue;
        for (int q : grid[size_t(v * gnx + u)])
          if (q != i && M[q].lead != i && M[q].v > .3f) {
            float ex = M[q].x - m.x, ey = M[q].y - m.y, al = (ex * dx + ey * dy) / d, si = (ex * dy - ey * dx) / d;
            if (al > 0 && al < 1.3f && std::fabs(si) < .5f) f = .35f;
          }
      }
    float want = std::min(v0, .25f + d * 1.6f) * clampT(std::cos(dh) * 1.3f, .08f, 1.f) * (m.went > 14 ? 1.f : f);
    m.v += clampT(want - m.v, -2.6f * dt, 1.4f * dt);
    float st = std::min(d, m.v * dt);
    m.x += dx / d * st;
    m.y += dy / d * st;
    m.z += (m.tz - m.z) * std::min(1.f, dt * 2);
    return d - st < .12f;
  };
  auto face = [&](float h) {
    m.v = 0;
    m.yaw = wrap(m.yaw + clampT(wrap(h - m.yaw), -3.2f * dt, 3.2f * dt));
  };
  if (m.ph == 1) {
    if (o->k == 'd' && hyp(m.tx - m.x, m.ty - m.y) < 1.1f) m.act = 6;
    if (go(m.tx, m.ty, m.v0)) m.ph = 2;
    if (m.went > 25) leave();
  } else if (m.ph == 2) {
    m.stay -= dt;
    m.hid = o->k == 'd';
    face(o->k == 'd' ? o->yaw + 3.14159f : o->yaw);
    m.act = o->k == 'w' ? 3 : o->k == 'b' ? 4 : o->k == 's' ? (std::fabs(wrap(o->yaw - m.yaw)) < .3f ? 5 : 0) : 6;
    if (o->k == 'b' && i % 3 == 0) m.act = 1;
    if (m.stay < 0) leave();
  } else if (m.ph == 3) {
    const Walk &w = W[m.w];
    V3 a = on(w.p, w.d, m.s - .5f), b = on(w.p, w.d, m.s + .5f), p = on(w.p, w.d, m.s);
    float tx = b.x - a.x, ty = b.y - a.y, l = std::max(1e-3f, hyp(tx, ty));
    m.tz = p.z;
    if (go(p.x - ty / l * m.lat, p.y + tx / l * m.lat, m.v0) || m.went > 25) {
      m.ph = 0;
      backW(i);
      return false;
    }
  } else if (m.ph == 4) {
    float x, y;
    if (m.went < 0) {
      m.went += dt;
      m.v = 0;
    } else if (!busDoor(m.bus, 0, x, y) || C[m.bus].dwell <= .2f || C[m.bus].v > .3f) {
      m.ph = o ? 2 : 3;
      m.stay = std::max(m.stay, 30.f);
      m.went = 0;
      if (o) m.ph = 1; /*missed it: back to the stop*/
    } else if (go(x, y, 1.5f)) {
      if (o) --o->n;
      m.spot = -1;
      ++stats.gotOn;
      m.ph = 5;
      m.hid = true;
      m.stay = 40 + rnd() * 90;
      m.v = 0;
    }
  } else if (m.ph == 5) {
    m.stay -= dt;
    if (m.stay < -150 || !C[m.bus].on) { // rode out of the map: someone else comes along where nobody looks
      for (int k = 0; k < 20; ++k) {
        int w = int(rnd() * W.size());
        if (W[w].cross || W[w].len < 8) continue;
        V3 a = on(W[w].p, W[w].d, W[w].len / 2);
        if (seen(a.x, a.y)) continue;
        m.w = w;
        m.s = W[w].len / 2;
        m.lat = m.latT = m.latH * W[w].w * .5f;
        m.x = m.y = 0;
        m.next = -1;
        m.ph = 0;
        m.hid = false;
        m.bus = -1;
        backW(i);
        return false;
      }
    }
  }
  return true;
}
void SFTraffic::mate(int i, float dt) { // the friend comes along and stands beside
  Man &m = M[i];
  Man &a = M[m.lead];
  if (!m.off) offW(i);
  m.w = a.w;
  m.s = a.s;
  m.dir = a.dir;
  m.act = a.act == 1 ? 0 : a.act;
  float sd = m.latH < a.latH ? -1.f : 1.f, in_ = a.hid || (a.act == 6) ? 0.f : 1.f;
  float h = a.ph == 2 && a.spot >= 0 && !a.hid ? SP[a.spot].yaw : a.yaw, g = a.ph == 2 && a.act == 5 ? .85f : .62f;
  float x = a.x - std::sin(h) * g * sd * in_, y = a.y + std::cos(h) * g * sd * in_, dx = x - m.x, dy = y - m.y, d = hyp(dx, dy);
  if (m.hid) {
    m.x = a.x;
    m.y = a.y;
    m.hid = a.hid;
    d = 0;
  }
  float want = d > .1f ? std::min(1.7f, d * 1.8f) : 0;
  m.v += clampT(want - m.v, -3.f * dt, 2.f * dt);
  if (d > .02f) {
    float st = std::min(d, m.v * dt);
    m.x += dx / d * st;
    m.y += dy / d * st;
  }
  m.z = a.z;
  float to = d > .35f ? std::atan2(dy, dx) : a.ph == 2 && a.act != 5 && a.act != 3 ? std::atan2(a.y - m.y, a.x - m.x) : h;
  m.yaw = wrap(m.yaw + clampT(wrap(to - m.yaw), -3.2f * dt, 3.2f * dt));
  if (a.ph == 2 && a.act == 4 && d < .3f) m.act = 2;
  if (d > .35f && m.act > 1) m.act = 0;
  if (a.hid && d < .25f) m.hid = true;
}
void SFTraffic::walk(int i, float dt) {
  Man &m = M[i];
  if (!m.on) return;
  {
    bool has = m.lead >= 0 && M[m.lead].on && M[m.lead].lead < 0, busy = has && M[m.lead].ph;
    if (has && !busy && m.off) { /*walks on beside the friend*/
      m.w = M[m.lead].w;
      m.hid = false;
      backW(i);
    }
    if (dt > 0 && (busy || m.ph)) {
      float ox = m.x, oy = m.y;
      bool away = true;
      if (busy) mate(i, dt);
      else away = errand(i, dt);
      if (away) {
        SFWalker &o = wout[i];
        o.x = m.x;
        o.y = m.y;
        o.z = m.z;
        o.yaw = m.yaw;
        o.speed = m.hid ? 0 : hyp(m.x - ox, m.y - oy) / dt;
        o.person = m.person;
        o.act = m.act;
        o.active = !m.hid;
        return;
      }
    }
    if (dt == 0 && (busy || m.ph)) {
      if (busy) {
        m.off = true;
        m.x = M[m.lead].x - std::sin(M[m.lead].yaw) * .62f;
        m.y = M[m.lead].y + std::cos(M[m.lead].yaw) * .62f;
        m.z = M[m.lead].z;
        m.yaw = M[m.lead].yaw;
        m.hid = M[m.lead].hid;
      }
      wout[i].active = false;
      return;
    }
  }
  float s0 = m.s;
  int w0_ = m.w;
  m.act = 0;
  if (m.lead >= 0 && M[m.lead].on && M[m.lead].lead < 0) { // side by side with a friend
    Man &a = M[m.lead];
    if (m.w != a.w) {
      auto &u = onW[m.w];
      u.erase(std::remove(u.begin(), u.end(), i), u.end());
      onW[a.w].push_back(i);
    }
    m.w = a.w;
    m.dir = a.dir;
    m.s = a.s - m.back * a.dir;
    m.v = a.v;
    m.road = a.road;
    m.wait = a.wait;
    m.next = a.next;
    m.act = a.act == 2 ? 2 : 0;
    float off = (a.lat > 0 ? -1 : 1) * .62f;
    m.lat += (a.lat + off - m.lat) * std::min(1.f, dt * 1.5f);
  } else {
    Walk *w = &W[m.w];
    float want = m.v0;
    bool road = w->cross && m.s > w->at0 && m.s < w->at1;
    if (m.hold > 0) {
      m.hold -= dt;
      want = 0;
    } else if (!w->cross && rnd() < dt * .004f)
      m.hold = 4 + rnd() * 22;
    float end = m.dir > 0 ? w->len - m.s : m.s;
    if (m.next < 0) {
      auto &n = w->nx[m.dir > 0 ? 1 : 0];
      if (!n.empty()) {
        float s = 0;
        for (int k : n) s += W[k].cross ? .55f : 1.f;
        float r = rnd() * s;
        for (int k : n) {
          m.next = k;
          if ((r -= W[k].cross ? .55f : 1.f) <= 0) break;
        }
      }
    }
    m.wait = false;
    if (w->cross && !road) {
      float c0 = m.dir > 0 ? w->at0 - m.s : m.s - w->at1;
      if (c0 > -.01f && c0 < w->len) {
        if (c0 < 1.3f) {
          bool ok = true;
          if (w->sig >= 0) {
            int st = walkNow(m.w, nullptr);
            ok = st == 1;
          } else {
            for (auto &b : w->by) {
              const Path &t = P[b.first];
              float sc = t.cross[b.second].s;
              for (int o : claims[b.first]) {
                const Car &y = C[o];
                float d = (y.path == b.first ? sc - y.s : sc + P[y.path].len - y.s) - y.len / 2;
                if (d > -y.len - 1 && d < 1 + y.v * 2.4f) ok = false;
              }
            }
            if (ok)
              for (auto &b : w->by) {
                const Path &t = P[b.first];
                if (t.from < 0) continue;
                for (auto &z : occ[t.from]) {
                  float d = P[t.from].len - z.s - z.h;
                  if (z.v > 1.5f && d < z.v * z.v / 5.f + 2) ok = false;
                }
              }
            if (m.waited > 6) ok = ok || rnd() < dt * .3f;
          }
          if (!ok) {
            m.wait = true;
            want = std::min(want, std::max(0.f, (c0 - .35f - .25f * (i % 4)) * 1.5f));
          }
        }
      }
    }
    if (w->cross && road) {
      want = std::max(want, 1.25f);
      m.hold = 0;
      if (w->sig >= 0 && walkNow(m.w, nullptr) != 1) want *= 1.22f;
    }
    for (auto &b : w->by) {
      const Path &t = P[b.first];
      const Path::Cross &x = t.cross[b.second];
      float dq = (x.q - m.s) * m.dir;
      if (std::fabs(dq) < 3) m.hold = 0;
      if (dq < 1.f || dq > 2.6f) continue;
      for (int o : claims[b.first]) {
        float ys;
        if (!where(C[o], b.first, ys)) continue;
        float h = C[o].len / 2 + .5f, sh = m.lat * (m.dir);
        (void)sh;
        // a car that stands and waits for us: pass in front of it
        if (x.s > ys - h - 1 && x.s < ys + h + (C[o].v > .5f ? C[o].v * .8f + 1.2f : C[o].stood > 1.2f ? -.35f : 1.2f)) {
          want = std::min(want, std::max(0.f, (dq - 1.5f) * 1.5f));
        }
      }
    }
    // others in front, the player too: step aside, slow down when it gets tight
    float hx = std::cos(m.yaw), hy = std::sin(m.yaw), side = 0, f = 1;
    auto other = [&](float ox, float oy, float ov, float oh, float r) {
      float dx = ox - m.x, dy = oy - m.y, a = dx * hx + dy * hy, l = -dx * hy + dy * hx;
      if (a > -.2f && a < 2.6f && std::fabs(l) < r) {
        float same = std::cos(oh - m.yaw);
        side += (l > 0 ? -1 : 1) * (r - std::fabs(l)) * (1.3f - a * .35f);
        if (a < 1.1f && a > 0 && std::fabs(l) < r * .62f) f = std::min(f, same > .3f ? clampT(ov / std::max(.3f, m.v0), .15f, 1.f) : .45f);
      }
    };
    int cx = int((m.x - gx) / 4), cy = int((m.y - gy) / 4);
    for (int a = -1; a < 2; ++a)
      for (int b = -1; b < 2; ++b) {
        int u = cx + a, v = cy + b;
        if (u < 0 || v < 0 || u >= gnx || v >= gny) continue;
        for (int o : grid[size_t(v * gnx + u)])
          if (o != i && M[o].lead != i) other(M[o].x, M[o].y, M[o].v, M[o].yaw, .72f);
      }
    if (pOn) other(px, py, 0, m.yaw + 3.14f, .95f);
    float hw = w->w * .5f;
    m.latT = clampT(m.latH * hw + side * .9f * m.dir, -hw, hw);
    m.lat += clampT(m.latT - m.lat, -.75f * dt, .75f * dt);
    want *= f;
    m.v += clampT(want - m.v, -2.6f * dt, 1.4f * dt);
    if (m.v < .03f && want < .03f) m.v = 0;
    m.waited = m.wait ? m.waited + dt : 0;
    m.s += m.v * m.dir * dt;
    end = m.dir > 0 ? w->len - m.s : m.s;
    if (end < 0) {
      if (m.next < 0 || W[m.next].len <= 0) {
        m.dir = -m.dir;
        m.s = clampT(m.s, 0.f, w->len);
        m.yaw += 3.14159f;
      } else {
        int n = m.next;
        V3 a = on(w->p, w->d, m.dir > 0 ? w->len : 0);
        auto &u = onW[m.w];
        u.erase(std::remove(u.begin(), u.end(), i), u.end());
        onW[n].push_back(i);
        Walk &z = W[n];
        float d0 = hyp(z.p[0].x - a.x, z.p[0].y - a.y), d1 = hyp(z.p.back().x - a.x, z.p.back().y - a.y);
        V3 k = on(w->p, w->d, m.s);
        m.w = n;
        m.dir = d0 <= d1 ? 1 : -1;
        m.s = m.dir > 0 ? -end : z.len + end;
        (void)k;
        m.next = -1;
        w = &z;
      }
    }
    m.road = w->cross && m.s > w->at0 - .1f && m.s < w->at1 + .1f;
    bool two = size_t(i + 1) < M.size() && M[i + 1].lead == i;
    if (m.hold > 0 && m.v < .1f) m.act = two ? 2 : 1;
    if (!w->cross && m.w == w0_ && !m.wait && m.hold <= 0 && dt > 0)
      for (int k : spW[m.w]) {
        const Spot &o = SP[k];
        if ((o.at - s0) * (o.at - m.s) > 0 || o.at == s0) continue;
        float open = o.k == 'd' && o.q >= .5f ? (hour > 8 && hour < 21 ? 1.f : .15f) : 1.f;
        if (rnd() < o.q * open * (o.k == 'd' ? .045f : o.k == 'w' ? .13f : o.k == 'b' ? .7f : .4f) && hyp(o.x - m.x, o.y - m.y) < 7) {
          begin(i, k, false);
          if (m.ph) break;
        }
      }
  }
  // where that is: the corner is cut round, so a walker turns in an arc
  const Walk &w = W[m.w];
  float e = .55f;
  V3 a = on(w.p, w.d, m.s - e), b = on(w.p, w.d, m.s + e), p = on(w.p, w.d, clampT(m.s, 0.f, w.len));
  float tx = (b.x - a.x), ty = (b.y - a.y), l = std::max(1e-3f, hyp(tx, ty));
  tx /= l;
  ty /= l;
  float X = p.x - ty * m.lat, Y = p.y + tx * m.lat;
  if (m.x == 0 && m.y == 0) {
    m.x = X;
    m.y = Y;
    m.yaw = std::atan2(ty, tx) + (m.dir < 0 ? 3.14159f : 0);
  }
  float ox = m.x, oy = m.y;
  float k = std::min(1.f, dt * 5.f);
  float mx = (X - m.x) * k, my = (Y - m.y) * k, ml = hyp(mx, my), cap = std::max(m.v, .5f) * 1.5f * dt;
  if (ml > cap && ml > 0) {
    mx *= cap / ml;
    my *= cap / ml;
  }
  m.x += mx;
  m.y += my;
  float h = m.v > .12f ? (hyp(m.x - ox, m.y - oy) > .2f * m.v * dt && dt > 0 ? std::atan2(m.y - oy, m.x - ox) : m.yaw) : m.yaw;
  if (m.wait && m.v < .2f) h = std::atan2(ty, tx) + (m.dir < 0 ? 3.14159f : 0);
  if (m.act == 2) { // two who talk turn to each other
    const Man &q = m.lead >= 0 ? M[m.lead] : M[i + 1];
    h = std::atan2(q.y - m.y, q.x - m.x);
  }
  m.z = p.z;
  m.yaw = wrap(m.yaw + clampT(wrap(h - m.yaw), -3.2f * dt, 3.2f * dt));
  SFWalker &o = wout[i];
  o.x = m.x;
  o.y = m.y;
  o.z = p.z;
  if (w.cross && m.road) o.z -= .15f;
  o.yaw = m.yaw;
  o.speed = dt > 0 ? hyp(m.x - ox, m.y - oy) / dt : 0;
  o.person = m.person;
  o.act = m.act;
  o.active = m.on;
}

void SFTraffic::Step(float dt) {
  T += dt;
  stats.time += dt;
  if (out.size() != C.size()) out.assign(C.size(), SFCar());
  if (wout.size() != M.size()) wout.assign(M.size(), SFWalker());
  for (auto &o : occ) o.clear();
  auto place = [&](int i) {
    Car &c = C[i];
    occ[c.path].push_back({c.s, c.len / 2, c.v, i});
    const Path &q = P[c.path];
    if (c.s < c.len / 2 && c.prev >= 0) occ[c.prev].push_back({P[c.prev].len + c.s, c.len / 2, c.v, i});
    for (auto &b : q.sib)
      if (c.s - c.len / 2 < b.second) occ[b.first].push_back({c.s, c.len / 2, c.v, i});
    if (c.s < c.len / 2 && c.prev >= 0)
      for (auto &b : P[c.prev].sib)
        if (P[c.prev].len + c.s - c.len / 2 < b.second) occ[b.first].push_back({P[c.prev].len + c.s, c.len / 2, c.v, i});
    if (c.sideT > c.sideD * .35f && c.sideFrom >= 0 && c.sideFrom != c.path) occ[c.sideFrom].push_back({c.s + c.sideS, c.len / 2, c.v, i});
    for (int o : q.share) {
      V3 a = at(q, c.s);
      float e, s = project(P[o], a.x, a.y, &e);
      {
        const Path &u = P[o];
        V3 t0 = s <= .01f ? at(u, 0) : at(u, u.len - .5f), t1 = s <= .01f ? at(u, .5f) : at(u, u.len);
        if (s <= .01f || s >= u.len - .01f) {
          float tx = (t1.x - t0.x) * 2, ty = (t1.y - t0.y) * 2, bx = s <= .01f ? t0.x : t1.x, by = s <= .01f ? t0.y : t1.y,
                f = (a.x - bx) * tx + (a.y - by) * ty;
          if (std::fabs(f) < c.len / 2 + .5f) {
            e = std::fabs(-(a.x - bx) * ty + (a.y - by) * tx);
            s += f;
          }
        }
      }
      if (e < 2.35f) occ[o].push_back({s, c.len / 2, c.v, i});
    }
  };
  for (size_t i = 0; i < C.size(); ++i)
    if (C[i].on) place((int)i);
  for (auto &g : grid) g.clear();
  for (size_t i = 0; i < M.size(); ++i)
    if (M[i].on && !M[i].hid) {
      int a = int((M[i].x - gx) / 4), b = int((M[i].y - gy) / 4);
      if (a >= 0 && b >= 0 && a < gnx && b < gny) grid[size_t(b * gnx + a)].push_back((int)i);
    }
  if (onW.size() == W.size() && dt == 0)
    for (size_t i = 0; i < M.size(); ++i)
      if (M[i].on && !M[i].off && !(M[i].lead >= 0 && M[M[i].lead].ph)) onW[M[i].w].push_back((int)i);
  for (size_t i = 0; i < C.size(); ++i) {
    Car &c = C[i];
    if (!c.on) {
      if (dt > 0 && rnd() < dt * .6f) spawn((int)i, false);
      if (!c.on) {
        out[i].active = false;
        continue;
      }
    }
    if (dt > 0) {
      lanes((int)i, dt);
      drive((int)i, dt);
      release((int)i);
      if (c.waited > 150) {
        V3 a = at(P[c.path], c.s);
        if (!seen(a.x, a.y)) {
          c.on = false;
          ++stats.rescued;
          log.push_back(Dump((int)i));
        }
      }
      if (!c.on) {
        for (auto &k : claims) k.erase(std::remove(k.begin(), k.end(), (int)i), k.end());
        out[i].active = false;
        continue;
      }
    }
    float wb = c.kind == 1 ? 3.1f : c.kind == 2 ? 2.4f : 1.35f;
    V3 a = along(c, -wb), b = along(c, wb);
    float yaw = std::atan2(b.y - a.y, b.x - a.x);
    SFCar &o = out[i];
    float mx = (a.x + b.x) / 2, my = (a.y + b.y) / 2;
    if (c.sideT > 0) {
      float u = c.sideT / c.sideD, k = u * u * (3 - 2 * u), sl = 6 * u * (1 - u) / c.sideD * c.side;
      mx += -std::sin(yaw) * c.side * k;
      my += std::cos(yaw) * c.side * k;
      yaw += std::atan2(-sl, std::max(2.f, c.v));
    }
    V3 f = along(c, wb + 1.6f);
    float y2 = std::atan2(f.y - b.y, f.x - b.x);
    o.x = mx;
    o.y = my;
    o.z = (a.z + b.z) / 2;
    o.yaw = wrap(yaw);
    o.pitch = std::atan2(b.z - a.z, 2 * wb);
    o.speed = c.v;
    o.steer = clampT(wrap(y2 - yaw) * 1.5f, -.6f, .6f);
    o.kind = c.kind;
    o.brake = c.acc < -.5f || c.v < .1f;
    o.length = c.len;
    o.line = c.line;
    o.active = true;
    o.lane = P[c.path].id;
    const Path &q = P[c.path];
    const Path *t = q.kind == 't' ? &q : c.turn >= 0 && q.len - c.s < 38 ? &P[c.turn] : nullptr;
    o.left = o.right = false;
    if (t && t->kind == 't') {
      o.left = t->m == 'L';
      o.right = t->m == 'R';
    }
    if (c.sideT > 0) {
      o.left = c.side < 0;
      o.right = c.side > 0;
    }
  }
  if (dt > 0) riders();
  for (size_t i = 0; i < M.size(); ++i) walk((int)i, dt);
}
std::string SFTraffic::Why(int i) const {
  const Car &c = C[i];
  return std::string(c.why) + " on " + P[c.path].name + (P[c.path].kind == 't' ? " (turning)" : "");
}
std::string SFTraffic::WhyWalker(int i) const {
  const Man &m = M[i];
  const Walk &w = W[m.w];
  char b[200];
  snprintf(b, 200, "%s %d at %.1f of %.1f (road %.1f-%.1f) lat %.1f of %.1f sig %d walk %d road %d wait %d v %.1f", w.cross ? "crossing" : "sidewalk",
           w.id, m.s, w.len, w.at0, w.at1, m.lat, w.w / 2, w.sig, walkNow(m.w, nullptr), m.road, m.wait, m.v);
  return b;
}
std::string SFTraffic::Dump(int i) const {
  const Car &c = C[i];
  char b[300];
  std::string r;
  snprintf(b, 300, "  car %d kind %d path %d %c s %.1f of %.1f v %.1f turn %d prev %d claim %d order %ld side %.1f why %s\n", i, c.kind, P[c.path].id,
           P[c.path].kind, c.s, P[c.path].len, c.v, c.turn >= 0 ? P[c.turn].id : -1, c.prev >= 0 ? P[c.prev].id : -1, c.claim, c.order, c.sideT,
           c.why);
  r = b;
  for (int k : {c.path, c.turn})
    if (k >= 0)
      for (auto &m : P[k].meet)
        for (int o : claims[m.o])
          if (o != i) {
            float ys = -99;
            where(C[o], m.o, ys);
            snprintf(b, 300, "    on %d meets %d from %.1f to %.1f, there %.1f to %.1f: car %d at %.1f order %ld path %d\n", P[k].id, P[m.o].id, m.a0,
                     m.a1, m.b0, m.b1, o, ys, C[o].order, P[C[o].path].id);
            r += b;
          }
  return r;
}
