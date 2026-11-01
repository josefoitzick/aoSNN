// Ver include/neat/lunar_sim.hpp. Traducción línea a línea de LunarLander.reset()/step() (Gymnasium 1.x) sobre la
// misma fuente Box2D 2.3 que envuelve pybox2d (external/pybox2d/Box2D), validada paso a paso en tests/validate_lunar_vs_gym.cpp.
#include "neat/lunar_sim.hpp"
#include <Box2D/Box2D.h>
#include <cmath>
#include <stdexcept>

namespace neat {

namespace {
constexpr double MAIN_ENGINE_POWER = 13.0;
constexpr double SIDE_ENGINE_POWER = 0.6;
constexpr float  LANDER_POLY[6][2] = {{-14, +17}, {-17, 0}, {-17, -10}, {+17, -10}, {+17, 0}, {+14, +17}};
constexpr double LEG_AWAY = 20, LEG_DOWN = 18, LEG_W = 2, LEG_H = 8, LEG_SPRING_TORQUE = 40;
constexpr double SIDE_ENGINE_HEIGHT = 14, SIDE_ENGINE_AWAY = 12, MAIN_ENGINE_Y_LOCATION = 4;
}

struct LunarSim::Impl : public b2ContactListener {
    double gravity;
    bool enable_wind; double wind_power, turbulence_power;
    int wind_idx = 0, torque_idx = 0;
    std::unique_ptr<b2World> world;
    b2Body* moon = nullptr;
    b2Body* lander = nullptr;
    b2Body* legs[2] = {nullptr, nullptr};
    b2RevoluteJoint* joints[2] = {nullptr, nullptr};
    bool leg_contact[2] = {false, false};
    bool game_over = false;
    bool has_prev = false;
    double prev_shaping = 0.0;
    double helipad_y = 0.0;

    Impl(double g, bool w, double wp, double tp) : gravity(g), enable_wind(w), wind_power(wp), turbulence_power(tp) {}

    void BeginContact(b2Contact* c) override {
        b2Body* a = c->GetFixtureA()->GetBody();
        b2Body* b = c->GetFixtureB()->GetBody();
        if (a == lander || b == lander) game_over = true;
        for (int i = 0; i < 2; i++) if (a == legs[i] || b == legs[i]) leg_contact[i] = true;
    }
    void EndContact(b2Contact* c) override {
        b2Body* a = c->GetFixtureA()->GetBody();
        b2Body* b = c->GetFixtureB()->GetBody();
        for (int i = 0; i < 2; i++) if (a == legs[i] || b == legs[i]) leg_contact[i] = false;
    }

    void destroy() {
        world.reset();   // destruye todos los cuerpos y joints
        moon = lander = nullptr; legs[0] = legs[1] = nullptr;
    }

    void build(const std::vector<double>& h_in, double fx, double fy, int wi, int ti) {
        wind_idx = wi; torque_idx = ti;
        destroy();
        world = std::make_unique<b2World>(b2Vec2(0.0f, static_cast<float>(gravity)));
        world->SetContactListener(this);
        game_over = false; has_prev = false; prev_shaping = 0.0;
        leg_contact[0] = leg_contact[1] = false;

        // --- terreno ---
        if (static_cast<int>(h_in.size()) != CHUNKS + 1) throw std::runtime_error("LunarSim: se esperan CHUNKS+1 alturas");
        std::vector<double> height(h_in);
        std::vector<double> chunk_x(CHUNKS);
        for (int i = 0; i < CHUNKS; i++) chunk_x[i] = W / (CHUNKS - 1) * i;
        helipad_y = H / 4;
        for (int k = -2; k <= 2; k++) height[CHUNKS / 2 + k] = helipad_y;
        std::vector<double> smooth_y(CHUNKS);
        for (int i = 0; i < CHUNKS; i++) {
            double hm1 = (i - 1 >= 0) ? height[i - 1] : height[CHUNKS];   // Python: height[-1] = último elemento
            smooth_y[i] = 0.33 * (hm1 + height[i] + height[i + 1]);
        }
        {
            b2BodyDef bd; bd.type = b2_staticBody;
            moon = world->CreateBody(&bd);
            b2EdgeShape base; base.Set(b2Vec2(0, 0), b2Vec2(static_cast<float>(W), 0));
            moon->CreateFixture(&base, 0.0f);   // fixture del constructor (fricción por defecto 0.2)
            for (int i = 0; i < CHUNKS - 1; i++) {
                b2EdgeShape e;
                e.Set(b2Vec2(static_cast<float>(chunk_x[i]), static_cast<float>(smooth_y[i])),
                              b2Vec2(static_cast<float>(chunk_x[i + 1]), static_cast<float>(smooth_y[i + 1])));
                b2FixtureDef fd; fd.shape = &e; fd.density = 0.0f; fd.friction = 0.1f;
                moon->CreateFixture(&fd);
            }
        }

        // --- módulo ---
        const float initial_x = static_cast<float>(W / 2), initial_y = static_cast<float>(H);
        {
            b2BodyDef bd; bd.type = b2_dynamicBody; bd.position.Set(initial_x, initial_y); bd.angle = 0.0f;
            lander = world->CreateBody(&bd);
            b2Vec2 v[6];
            for (int i = 0; i < 6; i++) v[i].Set(LANDER_POLY[i][0] / static_cast<float>(SCALE), LANDER_POLY[i][1] / static_cast<float>(SCALE));
            b2PolygonShape poly; poly.Set(v, 6);
            b2FixtureDef fd; fd.shape = &poly; fd.density = 5.0f; fd.friction = 0.1f; fd.restitution = 0.0f;
            fd.filter.categoryBits = 0x0010; fd.filter.maskBits = 0x001;
            lander->CreateFixture(&fd);
            lander->ApplyForceToCenter(b2Vec2(static_cast<float>(fx), static_cast<float>(fy)), true);
        }

        // --- patas ---
        int k = 0;
        for (int i = -1; i <= 1; i += 2, k++) {
            b2BodyDef bd; bd.type = b2_dynamicBody;
            bd.position.Set(initial_x - i * static_cast<float>(LEG_AWAY / SCALE), initial_y);
            bd.angle = i * 0.05f;
            b2Body* leg = world->CreateBody(&bd);
            b2PolygonShape box; box.SetAsBox(static_cast<float>(LEG_W / SCALE), static_cast<float>(LEG_H / SCALE));
            b2FixtureDef fd; fd.shape = &box; fd.density = 1.0f; fd.restitution = 0.0f;
            fd.filter.categoryBits = 0x0020; fd.filter.maskBits = 0x001;
            leg->CreateFixture(&fd);
            b2RevoluteJointDef rjd;
            rjd.bodyA = lander; rjd.bodyB = leg;
            rjd.localAnchorA.Set(0, 0);
            rjd.localAnchorB.Set(i * static_cast<float>(LEG_AWAY / SCALE), static_cast<float>(LEG_DOWN / SCALE));
            rjd.referenceAngle = leg->GetAngle() - lander->GetAngle();   // pybox2d lo fija así al crear la def con kwargs (Box2D_joints.i)
            rjd.enableMotor = true; rjd.enableLimit = true;
            rjd.maxMotorTorque = static_cast<float>(LEG_SPRING_TORQUE);
            rjd.motorSpeed = 0.3f * i;
            if (i == -1) { rjd.lowerAngle = 0.4f;  rjd.upperAngle = 0.9f; }    // Python: +0.9-0.5 y +0.9 (double -> float)
            else         { rjd.lowerAngle = -0.9f; rjd.upperAngle = -0.4f; }
            joints[k] = static_cast<b2RevoluteJoint*>(world->CreateJoint(&rjd));
            legs[k] = leg;
        }
    }

    LunarObs step(int action, double d0, double d1) {
        if (enable_wind && !(leg_contact[0] || leg_contact[1])) {
            double wind_mag = std::tanh(std::sin(0.02 * wind_idx) + std::sin(M_PI * 0.01 * wind_idx)) * wind_power;
            wind_idx++;
            lander->ApplyForceToCenter(b2Vec2(static_cast<float>(wind_mag), 0.0f), true);
            double torque_mag = std::tanh(std::sin(0.02 * torque_idx) + std::sin(M_PI * 0.01 * torque_idx)) * turbulence_power;
            torque_idx++;
            lander->ApplyTorque(static_cast<float>(torque_mag), true);
        }
        double tip0 = std::sin(lander->GetAngle()), tip1 = std::cos(lander->GetAngle());
        double side0 = -tip1, side1 = tip0;
        double dispersion[2] = {d0 / SCALE, d1 / SCALE};
        double m_power = 0.0, s_power = 0.0;
        b2Vec2 pos = lander->GetPosition();
        if (action == 2) {
            m_power = 1.0;
            double ox = tip0 * (MAIN_ENGINE_Y_LOCATION / SCALE + 2 * dispersion[0]) + side0 * dispersion[1];
            double oy = -tip1 * (MAIN_ENGINE_Y_LOCATION / SCALE + 2 * dispersion[0]) - side1 * dispersion[1];
            b2Vec2 impulse_pos(static_cast<float>(pos.x + ox), static_cast<float>(pos.y + oy));
            lander->ApplyLinearImpulse(b2Vec2(static_cast<float>(-ox * MAIN_ENGINE_POWER * m_power),
                                              static_cast<float>(-oy * MAIN_ENGINE_POWER * m_power)), impulse_pos, true);
        }
        if (action == 1 || action == 3) {
            int direction = action - 2;
            s_power = 1.0;
            double ox = tip0 * dispersion[0] + side0 * (3 * dispersion[1] + direction * SIDE_ENGINE_AWAY / SCALE);
            double oy = -tip1 * dispersion[0] - side1 * (3 * dispersion[1] + direction * SIDE_ENGINE_AWAY / SCALE);
            b2Vec2 impulse_pos(static_cast<float>(pos.x + ox - tip0 * 17 / SCALE),
                               static_cast<float>(pos.y + oy + tip1 * SIDE_ENGINE_HEIGHT / SCALE));
            lander->ApplyLinearImpulse(b2Vec2(static_cast<float>(-ox * SIDE_ENGINE_POWER * s_power),
                                              static_cast<float>(-oy * SIDE_ENGINE_POWER * s_power)), impulse_pos, true);
        }
        world->Step(1.0f / FPS, 6 * 30, 2 * 30);

        pos = lander->GetPosition();
        b2Vec2 vel = lander->GetLinearVelocity();
        LunarObs o;
        o.s[0] = (pos.x - W / 2) / (W / 2);
        o.s[1] = (pos.y - (helipad_y + LEG_DOWN / SCALE)) / (H / 2);
        o.s[2] = vel.x * (W / 2) / FPS;
        o.s[3] = vel.y * (H / 2) / FPS;
        o.s[4] = lander->GetAngle();
        o.s[5] = 20.0 * lander->GetAngularVelocity() / FPS;
        o.s[6] = leg_contact[0] ? 1.0 : 0.0;
        o.s[7] = leg_contact[1] ? 1.0 : 0.0;

        double shaping = -100 * std::sqrt(o.s[0] * o.s[0] + o.s[1] * o.s[1])
                         - 100 * std::sqrt(o.s[2] * o.s[2] + o.s[3] * o.s[3])
                         - 100 * std::fabs(o.s[4]) + 10 * o.s[6] + 10 * o.s[7];
        double reward = has_prev ? shaping - prev_shaping : 0.0;
        prev_shaping = shaping; has_prev = true;
        reward -= m_power * 0.30;
        reward -= s_power * 0.03;
        o.terminated = false;
        if (game_over || std::fabs(o.s[0]) >= 1.0) { o.terminated = true; reward = -100; }
        if (!lander->IsAwake()) { o.terminated = true; reward = +100; }
        o.reward = reward;
        return o;
    }
};

LunarSim::LunarSim(double gravity, bool enable_wind, double wind_power, double turbulence_power)
    : p(std::make_unique<Impl>(gravity, enable_wind, wind_power, turbulence_power)) {}
LunarSim::~LunarSim() = default;

LunarObs LunarSim::reset(const std::vector<double>& heights, double fx, double fy, int wind_idx, int torque_idx) {
    p->build(heights, fx, fy, wind_idx, torque_idx);
    return p->step(0, 0.0, 0.0);   // Gymnasium: reset() devuelve step(0); la dispersión se sortea pero no se usa
}

LunarObs LunarSim::step(int action, double disp0, double disp1) { return p->step(action, disp0, disp1); }

void LunarSim::legJoint(int k, double& angle, double& speed) const {
    angle = p->joints[k]->GetJointAngle(); speed = p->joints[k]->GetJointSpeed();
}

} // namespace neat
