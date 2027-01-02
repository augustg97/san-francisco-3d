// Cars, buses, cable cars and walkers of San Francisco on the graph in traffic.json. Plain C++17, no engine needed.
// Page metres (x east, y north, z up), radians counter-clockwise from east, seconds. Step it at a fixed 1/20 s.
#pragma once
#include <cstddef>
#include <cstdint>
#include <string>
#include <vector>

struct SFCar {
  float x = 0, y = 0, z = 0, yaw = 0, pitch = 0, speed = 0, steer = 0;
  int kind = 0; /*0 car 1 bus 2 cable car*/
  bool brake = false, left = false, right = false, active = false;
  float length = 4.6f;
  int lane = -1;
  int line = -1; /*cable cars: 0 Powell-Mason 1 Powell-Hyde 2 California*/
};
struct SFWalker {
  float x = 0, y = 0, z = 0, yaw = 0, speed = 0;
  int person = 0;
  bool active = false; /*false also while inside a shop or a bus*/
  int act = 0;         /*0 walks or waits 1 phone 2 talks 3 looks into a window 4 waits for the bus 5 sits 6 goes through a door*/
};

class SFTraffic {
public:
  bool Load(const char *json, size_t n);
  void Start(int cars, int walkers, unsigned seed); // a tenth of the cars become buses, as far as there are routes; cable cars come on top
  void SetPlayer(float x, float y, bool present) {
    px = x;
    py = y;
    pOn = present;
  }
  void SetFocus(float x, float y, float radius) {
    fx = x;
    fy = y;
    fr = radius;
  } // nothing appears or vanishes inside this circle
  void SetHour(float h) { hour = h; }
  void Step(float dt);
  const std::vector<SFCar> &Cars() const { return out; }
  const std::vector<SFWalker> &Walkers() const { return wout; }
  int SignalState(int signal, int axis) const; // 0 red 1 yellow 2 green; signals and crossings by their place in the file's lists
  int WalkState(int crossing) const;           // 0 stop 1 walk 2 flashing
  float WalkLeft(int crossing) const;          // seconds until the people must be across, for the countdown
  double Clock() const { return T; }
  const std::string &Error() const { return err; }
  // for tests
  struct Stats {
    long entered = 0, left = 0, rescued = 0, redRun = 0, stopRun = 0, gotOn = 0, gotOff = 0;
    double dist = 0, time = 0;
  } stats;
  std::vector<std::string> log; // where vehicles had to be taken out
  std::string Why(int car) const;
  std::string WhyWalker(int w) const;
  std::string Dump(int car) const;

private:
  struct V3 {
    float x, y, z;
  };
  struct Path {
    int id = -1;
    char kind = 'c'; /*c car b bus-only k cable t turn*/
    std::vector<V3> p;
    std::vector<float> d;
    float len = 0, v = 11;
    std::vector<int> next;
    int left = -1, right = -1;
    bool edgeIn = false, edgeOut = false;
    char stop = 0; /*s signal t stop sign*/
    float at = 0;
    int sig = -1, ax = 0;
    char m = 'S';
    int from = -1, to = -1, junction = -1;
    bool onred = false;
    std::vector<float> closed;
    struct Meet {
      int o;
      float a0, a1, b0, b1;
    };
    std::vector<Meet> meet;
    std::vector<int> yield;
    struct Cross {
      int c;
      float s, q;
    };
    std::vector<Cross> cross;
    std::vector<std::pair<int, float>> up;
    std::vector<std::pair<float, int>> stops;
    struct Share {
      int o;
    };
    std::vector<int> share;
    std::vector<std::pair<int, float>> sib;
    float weight = 1;
    std::string name;
    int line = -1;
  };
  struct Signal {
    int id;
    double cycle, off;
    double g[3][2] = {};
    double yellow;
  };
  struct Walk {
    int id;
    bool cross;
    std::vector<V3> p;
    std::vector<float> d;
    float len = 0, w = 2;
    std::vector<int> nx[2];
    float at0 = 0, at1 = 0;
    int sig = -1;
    double w0 = 0, w1 = 0, g1 = 0;
    bool edge = false;
    std::vector<std::pair<int, int>> by; /*turn, index in its cross list*/
  };
  struct Occ {
    float s, h, v;
    int car;
  };
  struct Car {
    int path = -1;
    float s = 0, v = 0, len = 4.6f, vmax = 1;
    int turn = -1, prev = -1, prev2 = -1;
    float stood = 0, waited = 0, dwell = 0;
    int stopDone = -1;
    double arrive = -1;
    bool claim = false;
    long order = 0;
    float side = 0, sideT = 0, sideD = 1;
    int sideFrom = -1;
    float sideS = 0;
    int route = -1, leg = 0, line = -1;
    int kind = 0;
    float acc = 0;
    float cool = 0;
    float aMax = 1.6f, gap = 1.2f;
    bool on = false;
    float yaw = 0;
    const char *why = "";
  };
  struct Man {
    int w = -1;
    float s = 0;
    int dir = 1;
    float v = 0, v0 = 1.3f, lat = 0, latT = 0, latH = 0, hold = 0;
    int lead = -1;
    float back = 0;
    int person = 0;
    bool on = false;
    int next = -1;
    float x = 0, y = 0, yaw = 0;
    bool road = false, wait = false;
    float waited = 0;
    // an errand away from the sidewalk's line: 1 on the way there 2 there 3 on the way back 4 to the bus door 5 on the bus
    int spot = -1, ph = 0, slot = 0, bus = -1, act = 0;
    float tx = 0, ty = 0, tz = 0, z = 0, stay = 0, went = 0;
    bool hid = false, off = false;
  };
  struct Spot {
    char k = 'd'; /*d door w window b bus s seat*/
    int walk = -1, cap = 99, lane = -1, n = 0;
    float at = 0, x = 0, y = 0, z = 0, yaw = 0, q = 0, s = 0;
  };
  struct Route {
    std::string name;
    std::vector<int> lanes;
  };

  std::vector<Path> P;
  std::vector<Signal> S;
  std::vector<Walk> W;
  std::vector<Route> RT;
  std::vector<int> idP, idW, idS;
  std::vector<Spot> SP;
  std::vector<std::vector<int>> spW; /*the spots of each sidewalk*/
  struct Junc {
    char type;
    std::vector<int> turns, lanes;
  };
  std::vector<Junc> J;
  std::vector<int> idJ;
  std::vector<Car> C;
  std::vector<Man> M;
  std::vector<std::vector<Occ>> occ;
  std::vector<std::vector<int>> claims;
  std::vector<std::vector<int>> onW;
  std::vector<SFCar> out;
  std::vector<SFWalker> wout;
  std::vector<int> in;
  float inSum = 0;
  double T = 0;
  uint64_t rs = 1;
  long orders = 1;
  float px = 0, py = 0;
  bool pOn = false;
  float fx = 0, fy = 0, fr = 0, hour = 12;
  std::string err;
  std::vector<std::vector<int>> grid;
  int gnx = 0, gny = 0;
  float gx = 0, gy = 0;

  float rnd();
  V3 at(const Path &q, float s) const;
  static V3 on(const std::vector<V3> &p, const std::vector<float> &d, float s);
  V3 along(const Car &c, float ds) const;
  float project(const Path &q, float x, float y, float *dist) const;
  int sigState(const Path &lane) const;
  int walkNow(int walk, float *left) const;
  int firstCross = 0;
  void begin(int i, int spot, bool there);
  bool errand(int i, float dt); /*true while the walker is off the sidewalk's line*/
  void mate(int i, float dt);
  void riders();
  void offW(int i);
  void backW(int i);
  bool busDoor(int car, int door, float &x, float &y) const;
  int choose(const Path &lane, const Car &c);
  bool spawn(int i, bool first);
  void plan(Car &c);
  bool where(const Car &y, int o, float &s) const;
  void release(int i);
  float ahead(int i, Car &c, float &lv);
  bool mayGo(int i, Car &c, float d, bool red);
  float crossing(const Path &t, float s, const Car &c, float front) const;
  void drive(int i, float dt);
  void lanes(int i, float dt);
  void walk(int i, float dt);
  void wspawn(int i, bool first);
  bool seen(float x, float y) const { return fr > 0 && (x - fx) * (x - fx) + (y - fy) * (y - fy) < fr * fr; }
};
