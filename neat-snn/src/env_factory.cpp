// Fábrica de entornos por nombre (la misma tabla que usa el binario y evoviz): mantiene aquí TODAS las convenciones de
// sufijos (_p, _h0, _fs<k>, _rn<k>, _nv, _wind, ...). Antes vivía en main.cpp.
#include "neat/environment.hpp"
#include "neat/mujoco_ant.hpp"
#include "neat/mujoco_dmc.hpp"
#include "neat/mujoco_gym.hpp"
#include "neat/mujoco_hopper.hpp"
#include "neat/mujoco_idp.hpp"
#include "neat/mujoco_walker.hpp"
#include "neat/lunar_sim.hpp"
#include "neat/slope.hpp"
#include <cstdio>
#include <string>

namespace neat {

std::unique_ptr<Environment> makeEnvironmentByName(const std::string& env_name, int max_steps, double pole2_half) {
    std::unique_ptr<Environment> env;
    {   // subida: sufijo _sl<k> (decimas de grado) en los robots MuJoCo de la tesis; debe fijarse antes de cargar el modelo
        auto sl = env_name.find("_sl");
        if (sl != std::string::npos && (env_name.rfind("mjidp", 0) == 0 || env_name.rfind("mjhopper", 0) == 0 || env_name.rfind("mjwalker", 0) == 0))
            neat::g_slope_deg = std::stoi(env_name.substr(sl + 3)) / 10.0;
        const bool tesis = env_name.rfind("mjidp", 0) == 0 || env_name.rfind("mjhopper", 0) == 0 || env_name.rfind("mjwalker", 0) == 0;
        auto gv = env_name.find("_gv"); if (tesis && gv != std::string::npos) neat::g_gravity_scale = std::stoi(env_name.substr(gv + 3)) / 100.0;
        if (env_name.rfind("mjidp", 0) == 0 && env_name.find("_inv") != std::string::npos) neat::g_ctrl_sign = -1.0;
        if ((env_name.rfind("mjhopper", 0) == 0 || env_name.rfind("mjwalker", 0) == 0) && env_name.find("_bk") != std::string::npos) neat::g_forward_sign = -1.0;
    }
    if (env_name.rfind("neutro_", 0) == 0) env = neat::makeNeutro(env_name);
    else if (env_name == "pendulum_sb") env = neat::makePendulumBalance(max_steps);
    else if (env_name.rfind("mjip", 0) == 0 || env_name.rfind("mjswimmer", 0) == 0 || env_name.rfind("mjhalfcheetah", 0) == 0 || env_name.rfind("mjreacher", 0) == 0) {   // InvertedPendulum | Swimmer | HalfCheetah | Reacher (v5), [_p], [_fs<k>]
        neat::MjGymSpec spec; bool ipenv = env_name.rfind("mjip", 0) == 0, hcenv = env_name.rfind("mjhalfcheetah", 0) == 0, reenv = env_name.rfind("mjreacher", 0) == 0;
        spec.pos_only = env_name.find("_p") != std::string::npos;
        auto fs = env_name.find("_fs"); int lib_fs = (ipenv || reenv) ? 2 : hcenv ? 5 : 4;
        spec.frame_skip = fs != std::string::npos ? std::stoi(env_name.substr(fs + 3)) : lib_fs;
        auto rn = env_name.find("_rn"); if (rn != std::string::npos) spec.reset_noise = std::stoi(env_name.substr(rn + 3)) / 100.0;   // _rn10 = 0.10
        spec.max_steps = max_steps > 0 && max_steps != 1000 ? max_steps : (reenv ? 50 : 1000 * lib_fs / spec.frame_skip);   // Reacher: 50 pasos (Gymnasium)
        env = ipenv ? neat::makeMjIp(spec) : hcenv ? neat::makeMjHalfCheetah(spec) : reenv ? neat::makeMjReacher(spec) : neat::makeMjSwimmer(spec);
    }
    else if (env_name.rfind("mjpusher", 0) == 0) {   // Pusher-v5 [_p] [_fs<k>]
        neat::MjGymSpec spec; spec.pos_only = env_name.find("_p") != std::string::npos;
        auto fs = env_name.find("_fs"); spec.frame_skip = fs != std::string::npos ? std::stoi(env_name.substr(fs + 3)) : 5;
        spec.max_steps = max_steps > 0 && max_steps != 1000 ? max_steps : 100 * 5 / spec.frame_skip;   // 100 pasos (Gymnasium)
        env = neat::makeMjPusher(spec);
    }
    else if (env_name.rfind("dmc_", 0) == 0) {   // dm_control: dmc_<tarea>[_p]
        neat::DmcSpec spec; std::string t = env_name.substr(4);
        if (t.size() > 2 && t.compare(t.size() - 2, 2, "_p") == 0) { spec.pos_only = true; t = t.substr(0, t.size() - 2); }
        spec.task = t; if (max_steps > 0 && max_steps != 1000) spec.max_steps = max_steps;
        env = neat::makeDmc(spec);
    }
    else if (env_name.rfind("mjant", 0) == 0) {   // mjant | mjant_p | mjant_c (Ant-v5), sufijos _h0 _fs<k> _rn<k>
        neat::MjAntSpec spec;
        spec.obs = env_name.rfind("mjant_p", 0) == 0 ? 0 : env_name.rfind("mjant_c", 0) == 0 ? 2 : 1;
        if (env_name.find("_h0") != std::string::npos) spec.healthy_reward = 0.0;
        auto fs = env_name.find("_fs"); if (fs != std::string::npos) spec.frame_skip = std::stoi(env_name.substr(fs + 3));
        auto rn = env_name.find("_rn"); if (rn != std::string::npos) spec.reset_noise = std::stoi(env_name.substr(rn + 3)) / 100.0;
        spec.max_steps = max_steps > 0 && max_steps != 1000 ? max_steps : 1000;
        env = neat::makeMjAnt(spec);
    }
    else if (env_name.rfind("mjwalker", 0) == 0) {   // mjwalker | mjwalker_p (Walker2d-v5), sufijos _h0 _fs<k> _rn<k>
        neat::MjWalkerSpec spec;
        spec.pos_only = env_name.rfind("mjwalker_p", 0) == 0;
        if (env_name.find("_h0") != std::string::npos) spec.healthy_reward = 0.0;
        auto fs = env_name.find("_fs"); if (fs != std::string::npos) spec.frame_skip = std::stoi(env_name.substr(fs + 3));
        auto rn = env_name.find("_rn"); if (rn != std::string::npos) spec.reset_noise = std::stoi(env_name.substr(rn + 3)) / 1000.0;
        spec.max_steps = max_steps > 0 && max_steps != 1000 ? max_steps : 1000;
        env = neat::makeMjWalker(spec);
    }
    else if (env_name.rfind("mjhopper", 0) == 0) {   // mjhopper | mjhopper_p (Hopper-v5), sufijo opcional _fs<k>
        neat::MjHopperSpec spec;
        spec.pos_only = env_name.rfind("mjhopper_p", 0) == 0;
        if (env_name.find("_h0") != std::string::npos) spec.healthy_reward = 0.0;
        auto fs = env_name.find("_fs");
        if (fs != std::string::npos) spec.frame_skip = std::stoi(env_name.substr(fs + 3));
        spec.max_steps = max_steps > 0 && max_steps != 1000 ? max_steps : 1000 * 4 / spec.frame_skip;
        env = neat::makeMjHopper(spec);
    }
    else if (env_name.rfind("mjidp", 0) == 0) {   // mjidp | mjidp_p (MuJoCo InvertedDoublePendulum-v5), sufijo opcional _fs<k> (ablación frame_skip)
        neat::MjIdpSpec spec;
        spec.pos_only = env_name.rfind("mjidp_p", 0) == 0;
        auto fs = env_name.find("_fs");
        if (fs != std::string::npos) spec.frame_skip = std::stoi(env_name.substr(fs + 3));
        spec.max_steps = max_steps > 0 && max_steps != 1000 ? max_steps : 1000 * 5 / spec.frame_skip;   // mismo horizonte (50 s)
        env = neat::makeMjIdp(spec);
    }
    else if (env_name.rfind("lunar", 0) == 0) {   // lunar | lunar_p | lunar_v, con sufijo opcional _wind
        neat::LunarSpec spec; spec.max_steps = max_steps;
        spec.wind = env_name.find("_wind") != std::string::npos;
        spec.mask = env_name.rfind("lunar_p", 0) == 0 ? 1 : env_name.rfind("lunar_v", 0) == 0 ? 2 : 0;
        env = neat::makeLunarLander(spec);
    }
    else if (env_name.rfind("pendulum", 0) == 0 || env_name.rfind("memory", 0) == 0 || env_name.rfind("popgym", 0) == 0 || env_name.rfind("bsuite", 0) == 0 || env_name.rfind("tmaze", 0) == 0) env = neat::makeEnvironment(env_name);
    else if (env_name.rfind("acrobot", 0) == 0) {
        neat::AcrobotSpec spec;
        spec.velocities = env_name.find("_nv") == std::string::npos;
        spec.balance    = env_name.find("_bal") != std::string::npos;
        spec.max_steps  = (max_steps == 1000 && !spec.balance) ? 500 : max_steps;
        env = neat::makeAcrobot(spec);
    }
    else {
        neat::CartPoleSpec spec;
        spec.double_pole = env_name.rfind("dpole", 0) == 0;
        spec.swingup     = env_name.find("_su") != std::string::npos || env_name.find("_sb") != std::string::npos;
        spec.balance     = env_name.find("_sb") != std::string::npos;
        spec.velocities  = env_name.find("_nv") == std::string::npos;
        spec.max_steps   = max_steps;
        spec.pole2_half  = pole2_half;
        {   // sufijos ronda 4b: _n<d> ruido obs d/10, _g<F> ráfagas ±F N, _a<d> ruido acción d/10 (p.ej. dpole_nv_n1_g5)
            int d;
            for (size_t p = env_name.find('_'); p != std::string::npos; p = env_name.find('_', p + 1)) {
                if (std::sscanf(env_name.c_str() + p, "_n%d", &d) == 1 && env_name.compare(p, 3, "_nv") != 0) spec.obs_noise = d / 10.0;
                else if (std::sscanf(env_name.c_str() + p, "_g%d", &d) == 1) spec.gust_force = d;
                else if (std::sscanf(env_name.c_str() + p, "_a%d", &d) == 1) spec.act_noise = d / 10.0;
                else if (env_name.compare(p, 6, "_gruau") == 0) spec.gruau = true;   // fitness de Gruau/Stanley (sólo dpole)
            }
        }
        env = neat::makeCartPole(spec);
    }

    return env;
}

} // namespace neat
