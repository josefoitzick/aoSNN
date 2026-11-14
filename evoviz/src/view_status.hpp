// evoviz: pantallas Estado (qué corre en cada máquina, cómo va, qué se detuvo) y Máquinas (conexiones y ajustes).
#pragma once
#include "view_study.hpp"

static void gauge(const char* id, const std::string& label, const std::string& value, const std::string& sub, float frac, unsigned col, float w) {
    ui::beginCard(id, ImVec2(w, ui::px(108)), ui::BG3, 12, ImGuiWindowFlags_NoScrollbar);
    ui::caption(label); ui::text(ui::F.h2, ui::TEXT, value);
    if (frac >= 0) ui::progressBar(frac, w - ui::px(24), ui::px(4), col, ui::BG1);
    ui::text(ui::F.small, ui::TEXT3, ui::ellipsize(ui::F.small, sub, w - ui::px(24)));
    ui::endCard();
}

static void statusRow(ImDrawList* dl, float x0, float w, const std::string& name, const std::string& mid, float frac, unsigned bar, const std::string& right, unsigned right_col = ui::TEXT2) {
    const ImVec2 p = ImGui::GetCursorScreenPos(); const float h = ui::px(30), cy = p.y + h * 0.5f;
    ImGui::Dummy(ImVec2(w, h));
    dl->AddLine(ImVec2(x0, p.y), ImVec2(x0 + w, p.y), ui::hex(ui::LINE));
    const float nw = w * 0.40f;
    ui::drawText(dl, ui::F.smallM, ImVec2(x0, cy - ui::F.smallM->FontSize * 0.5f), ui::hex(ui::TEXT), ui::ellipsize(ui::F.smallM, name, nw - ui::px(10)));
    ui::drawTextRight(dl, ui::F.small, ImVec2(x0 + nw + ui::px(58), cy - ui::F.small->FontSize * 0.5f), ui::hex(ui::TEXT2), mid);
    if (frac >= 0) ui::drawProgress(dl, ImVec2(x0 + nw + ui::px(68), cy - ui::px(3)), frac, ui::px(90), ui::px(6), bar, ui::BG1);
    ui::drawTextRight(dl, ui::F.small, ImVec2(x0 + w, cy - ui::F.small->FontSize * 0.5f), ui::hex(right_col), ui::ellipsize(ui::F.small, right, w - nw - ui::px(175)));
}

static void machinePanel(App& a, const Machine& m, float w, float h) {
    ImGui::PushID(m.name.c_str());
    ui::beginCard("m", ImVec2(w, h), ui::BG2, 18);
    ImDrawList* dl = ImGui::GetWindowDrawList(); const float iw = ImGui::GetContentRegionAvail().x, x0 = ImGui::GetCursorScreenPos().x;
    auto it = a.lib.catalogs.find(m.name); const Catalog* c = it == a.lib.catalogs.end() ? nullptr : &it->second;
    auto job = a.lib.activeJob(m.name);
    // cabecera
    const ImVec2 hp = ImGui::GetCursorScreenPos();
    ui::text(ui::F.h2, ui::TEXT, m.name);
    ImGui::SameLine(0, ui::px(10)); ImGui::SetCursorPosY(ImGui::GetCursorPosY() + ui::px(3));
    ui::chip(m.kind == "local" ? "Este equipo" : m.dest(), ui::TEXT2, ui::BG3, m.kind == "local" ? ICON_FA_HARD_DRIVE : ICON_FA_SERVER);
    ImGui::SetCursorScreenPos(ImVec2(hp.x + iw - ui::px(118), hp.y - ui::px(2)));
    if (ui::button("upd", "Actualizar", ui::BtnSecondary, ICON_FA_ARROWS_ROTATE, ui::px(118), !job, ui::px(30))) a.lib.refresh(m.name);
    ImGui::SetCursorScreenPos(ImVec2(hp.x, hp.y + ui::px(34)));
    // estado de la conexión: último trabajo de esta máquina
    std::shared_ptr<Job> last; for (auto& j : a.lib.jobs) if (j->machine == m.name && j->finished() && j->kind != "remove") last = j;
    if (job) { ui::chipInfo(job->state.load() == Job::Queued ? "En cola" : "Trabajando", ICON_FA_ARROWS_ROTATE); ImGui::SameLine(0, ui::px(8)); ImGui::SetCursorPosY(ImGui::GetCursorPosY() + ui::px(2)); ui::text(ui::F.small, ui::TEXT2, job->step()); }
    else if (last && last->state.load() == Job::Failed) { ui::chipCrit("Sin conexión"); }
    else if (c && c->ok) { const double age = nowUnix() - c->generated; if (age < 20 * 60) ui::chipGood("Al día"); else ui::chipWarn("Desactualizado"); ImGui::SameLine(0, ui::px(8)); ImGui::SetCursorPosY(ImGui::GetCursorPosY() + ui::px(2)); ui::text(ui::F.small, ui::TEXT3, "leído " + humanAgo(age)); }
    else ui::chip("Sin leer", ui::TEXT2, ui::BG3, ICON_FA_CIRCLE_INFO);
    if (last && last->state.load() == Job::Failed && !job) { ui::vspace(4); ui::banner(friendlyError(last->error()), 2); }
    if (!c || !c->ok) {
        ui::vspace(8);
        ui::emptyState(ICON_FA_SATELLITE_DISH, "Sin datos de " + m.name, m.kind == "ssh" ? "Pulsa Actualizar para leer sus campañas. Si falla, revisa la conexión en Máquinas." : "Pulsa Actualizar para leer la carpeta.", 30);
        ui::endCard(); ImGui::PopID(); return;
    }
    const MachineStatus& st = c->status;
    ui::vspace(6);
    // indicadores
    const float gap = ui::px(10), gw = (iw - 2 * gap) / 3;
    const double load = st.load.empty() ? 0.0 : st.load[0];
    gauge("g1", "Carga", ui::fmt("%.0f", load), ui::fmt("de %d núcleos lógicos", st.ncpu), st.ncpu ? static_cast<float>(load / st.ncpu) : 0.f, load > st.ncpu ? ui::WARN : ui::ACCENT, gw); ImGui::SameLine(0, gap);
    gauge("g2", "Nuestras hebras", ui::fmt("%d", st.threads), ui::fmt("%d procesos neat_snn", st.procs), st.ncpu ? static_cast<float>(st.threads) / st.ncpu : 0.f, ui::ACCENT, gw); ImGui::SameLine(0, gap);
    gauge("g3", "Disco libre", humanBytes(st.disk_free), "de " + humanBytes(st.disk_total), st.disk_total > 0 ? static_cast<float>(1.0 - st.disk_free / st.disk_total) : 0.f, st.disk_total > 0 && st.disk_free / st.disk_total < 0.1 ? ui::WARN : ui::ACCENT, gw);
    // trabajos del planificador
    ui::vspace(8); ui::caption(st.has_slurm ? "Cola SLURM" : "Sesiones tmux");
    if (st.has_slurm) {
        if (st.slurm.empty()) ui::text(ui::F.small, ui::TEXT3, "Sin trabajos en la cola.");
        for (auto& s : st.slurm) statusRow(dl, x0, iw, s.name, ui::fmt("%d", s.running), -1.f, 0, s.pending ? ui::fmt("%d corriendo · %d en espera (%s) · %s", s.running, s.pending, s.reason.c_str(), s.partition.c_str()) : ui::fmt("%d corriendo · %s", s.running, s.partition.c_str()));
    } else {
        if (st.tmux.empty()) ui::text(ui::F.small, ui::TEXT3, "Sin sesiones tmux abiertas.");
        float x = 0; const float maxw = iw;
        for (auto& s : st.tmux) { const float cw = ui::textSize(ui::F.tiny, s).x + ui::px(40); if (x > 0 && x + cw < maxw) ImGui::SameLine(0, ui::px(6)); else x = 0; ui::chip(s, ui::TEXT2, ui::BG3, ICON_FA_TERMINAL); x += cw + ui::px(6); }
    }
    // en curso
    ui::vspace(8); ui::caption("En curso");
    int n_act = 0;
    for (auto& f : c->folders) if (f.n_running > 0) {
        n_act++;
        statusRow(dl, x0, iw, f.name, ui::fmt("%d/%d", f.n_done, f.expected), static_cast<float>(f.progress), ui::ACCENT,
                  ui::fmt("%d corriendo", f.n_running) + (f.n_stalled ? ui::fmt(" · %d detenidas", f.n_stalled) : "") + (f.eta_s > 0 ? " · fin en " + humanDuration(f.eta_s) : ""), f.n_stalled ? ui::WARN : ui::TEXT2);
    }
    for (auto& o : c->optuna) if (o.count("RUNNING") > 0) {
        n_act++;
        statusRow(dl, x0, iw, o.name, ui::fmt("%d/%d", o.done, o.target), o.target ? static_cast<float>(o.done) / o.target : 0.f, ui::ACCENT,
                  ui::fmt("%d pruebas corriendo", o.count("RUNNING")) + (o.count("PRUNED") ? ui::fmt(" · %d podadas", o.count("PRUNED")) : "") + (o.count("FAIL") ? ui::fmt(" · %d fallidas", o.count("FAIL")) : "") + (o.eta_s > 0 ? " · fin en " + humanDuration(o.eta_s) : ""),
                  o.count("FAIL") ? ui::WARN : ui::TEXT2);
    }
    if (!n_act) ui::text(ui::F.small, ui::TEXT3, "Nada corriendo ahora.");
    // detenidas hace poco (cortes, caídas, esperas de reanudación)
    std::vector<const FolderInfo*> stalled;
    for (auto& f : c->folders) if (f.n_stalled > 0 && nowUnix() - f.last_activity < 7 * 86400.0) stalled.push_back(&f);
    std::sort(stalled.begin(), stalled.end(), [](const FolderInfo* x, const FolderInfo* y) { return x->last_activity > y->last_activity; });
    if (!stalled.empty()) {
        ui::vspace(8); ui::caption("Detenidas en los últimos 7 días");
        for (size_t i = 0; i < stalled.size() && i < 8; i++) { const FolderInfo& f = *stalled[i];
            statusRow(dl, x0, iw, f.name, ui::fmt("%d/%d", f.n_done, f.expected), static_cast<float>(f.progress), ui::WARN, ui::fmt("%d sin terminar · última escritura %s", f.n_stalled, humanAgo(nowUnix() - f.last_activity).c_str()), ui::WARN); }
        if (stalled.size() > 8) ui::text(ui::F.small, ui::TEXT3, ui::fmt("y %zu carpetas más", stalled.size() - 8));
    }
    // terminadas hace poco
    std::vector<const FolderInfo*> recent;
    for (auto& f : c->folders) if (f.n_running == 0 && f.complete() && nowUnix() - f.last_activity < 2 * 86400.0) recent.push_back(&f);
    std::sort(recent.begin(), recent.end(), [](const FolderInfo* x, const FolderInfo* y) { return x->last_activity > y->last_activity; });
    if (!recent.empty()) {
        ui::vspace(8); ui::caption("Terminadas en las últimas 48 h");
        for (size_t i = 0; i < recent.size() && i < 8; i++) { const FolderInfo& f = *recent[i]; statusRow(dl, x0, iw, f.name, ui::fmt("%d/%d", f.n_done, f.expected), 1.f, ui::GOOD, "terminó " + humanAgo(nowUnix() - f.last_activity)); }
    }
    ui::endCard(); ImGui::PopID();
}

static void viewStatus(App& a, ImVec2 pos, ImVec2 size) {
    ImGui::SetNextWindowPos(pos); ImGui::SetNextWindowSize(size);
    ImGui::PushStyleColor(ImGuiCol_WindowBg, ui::hex(ui::BG0)); ImGui::PushStyleVar(ImGuiStyleVar_WindowPadding, ImVec2(ui::px(28), ui::px(22)));
    ImGui::Begin("##status", nullptr, ImGuiWindowFlags_NoDecoration | ImGuiWindowFlags_NoMove | ImGuiWindowFlags_NoSavedSettings | ImGuiWindowFlags_NoBringToFrontOnFocus);
    ui::text(ui::F.h1, ui::TEXT, "Estado de las máquinas");
    ui::text(ui::F.body, ui::TEXT2, "Lo que corre ahora, cuánto falta y qué se detuvo, según la última lectura de cada máquina.");
    ui::vspace(8);
    std::vector<const Machine*> ms; for (auto& m : a.lib.machines) if (m.enabled) ms.push_back(&m);
    if (ms.empty()) ui::emptyState(ICON_FA_SERVER, "No hay máquinas configuradas", "Agrega una en Máquinas.", 80);
    const float W = ImGui::GetContentRegionAvail().x - ui::px(4), gap = ui::px(14);
    const int cols = std::max(1, std::min(static_cast<int>(ms.size()), static_cast<int>(W / ui::px(520))));
    const float cw = (W - gap * (cols - 1)) / cols, ch = std::max(ui::px(420), ImGui::GetContentRegionAvail().y - ui::px(8));
    for (size_t i = 0; i < ms.size(); i++) { if (i % cols) ImGui::SameLine(0, gap); machinePanel(a, *ms[i], cw, ch); }
    ImGui::End(); ImGui::PopStyleVar(); ImGui::PopStyleColor();
}

// ---------------------------------------------------------------- Máquinas y ajustes

static void copyRow(const std::string& label, const std::string& cmd) {
    ImDrawList* dl = ImGui::GetWindowDrawList(); const ImVec2 p = ImGui::GetCursorScreenPos(); const float w = ImGui::GetContentRegionAvail().x, h = ui::px(34);
    dl->AddRectFilled(p, ImVec2(p.x + w, p.y + h), ui::hex(ui::BG0), ui::px(6));
    ui::drawText(dl, ui::F.mono, ImVec2(p.x + ui::px(12), p.y + (h - ui::F.mono->FontSize) * 0.5f), ui::hex(ui::TEXT), ui::ellipsize(ui::F.mono, cmd, w - ui::px(110)));
    ImGui::SetCursorScreenPos(ImVec2(p.x + w - ui::px(88), p.y + ui::px(3)));
    if (ui::button(label.c_str(), "Copiar", ui::BtnGhost, ICON_FA_COPY, ui::px(84), true, ui::px(28))) ImGui::SetClipboardText(cmd.c_str());
    ImGui::SetCursorScreenPos(ImVec2(p.x, p.y + h)); ImGui::Dummy(ImVec2(w, ui::px(4)));
}

static void viewSettings(App& a, ImVec2 pos, ImVec2 size, bool& rebuild_fonts) {
    ImGui::SetNextWindowPos(pos); ImGui::SetNextWindowSize(size);
    ImGui::PushStyleColor(ImGuiCol_WindowBg, ui::hex(ui::BG0)); ImGui::PushStyleVar(ImGuiStyleVar_WindowPadding, ImVec2(ui::px(28), ui::px(22)));
    ImGui::Begin("##settings", nullptr, ImGuiWindowFlags_NoDecoration | ImGuiWindowFlags_NoMove | ImGuiWindowFlags_NoSavedSettings | ImGuiWindowFlags_NoBringToFrontOnFocus);
    ui::text(ui::F.h1, ui::TEXT, "Máquinas y ajustes");
    ui::text(ui::F.body, ui::TEXT2, "De dónde lee evoviz las campañas. La app usa el ssh de este equipo: sirve la misma conexión con la que ya entras por terminal (llave, VPN, alias).");
    ui::vspace(8);
    const float W = std::min(ImGui::GetContentRegionAvail().x - ui::px(4), ui::px(1240)), gap = ui::px(14), lw = ui::px(300), rw = W - lw - gap, H = ui::px(640);
    // ---- lista
    ui::beginCard("list", ImVec2(lw, H), ui::BG2, 14);
    ui::caption("Máquinas"); ui::vspace(2);
    a.set_machine = std::max(0, std::min(a.set_machine, static_cast<int>(a.lib.machines.size()) - 1));
    for (size_t i = 0; i < a.lib.machines.size(); i++) {
        const Machine& m = a.lib.machines[i]; ImDrawList* dl = ImGui::GetWindowDrawList(); const ImVec2 p = ImGui::GetCursorScreenPos(); const float w = ImGui::GetContentRegionAvail().x, h = ui::px(50);
        ImGui::PushID(static_cast<int>(i)); ImGui::InvisibleButton("m", ImVec2(w, h)); ImGui::PopID();
        const bool sel = static_cast<int>(i) == a.set_machine, hov = ImGui::IsItemHovered(); if (ImGui::IsItemClicked()) a.set_machine = static_cast<int>(i);
        if (sel) dl->AddRectFilled(p, ImVec2(p.x + w, p.y + h), ui::hex(ui::ACCENT_LO), ui::px(7)); else if (hov) dl->AddRectFilled(p, ImVec2(p.x + w, p.y + h), ui::hex(ui::BG3), ui::px(7));
        ui::drawText(dl, ui::F.body, ImVec2(p.x + ui::px(12), p.y + ui::px(15)), ui::hex(m.enabled ? ui::TEXT2 : ui::TEXT4), m.kind == "local" ? ICON_FA_HARD_DRIVE : ICON_FA_SERVER);
        ui::drawText(dl, ui::F.bodyM, ImVec2(p.x + ui::px(40), p.y + ui::px(7)), ui::hex(m.enabled ? ui::TEXT : ui::TEXT3), m.name);
        ui::drawText(dl, ui::F.small, ImVec2(p.x + ui::px(40), p.y + ui::px(27)), ui::hex(ui::TEXT3), ui::ellipsize(ui::F.small, m.kind == "local" ? m.root : m.dest() + ":" + m.root, w - ui::px(50)));
    }
    ui::vspace(6);
    if (ui::button("add", "Agregar máquina", ui::BtnSecondary, ICON_FA_PLUS, ImGui::GetContentRegionAvail().x, true, ui::px(32))) {
        Machine m; m.name = "nueva"; m.host = "nombre-o-alias"; a.lib.machines.push_back(m); a.set_machine = static_cast<int>(a.lib.machines.size()) - 1; a.e_loaded = -1;
    }
    ui::vspace(14); ui::caption("Vigilancia"); ui::vspace(2);
    { bool au = a.autoRefresh(); ImGui::PushFont(ui::F.small);
      if (ImGui::Checkbox("leer las máquinas cada 10 min", &au)) { a.lib.prefs["auto_refresh"] = au ? "1" : "0"; a.lib.saveSettings(); }
      ImGui::PopFont(); ui::textWrapped(ui::F.small, ui::TEXT3, "Con la app abierta, avisa cuando una campaña termina o se detiene."); }
    ui::vspace(10); ui::caption("Apariencia"); ui::vspace(2);
    ui::text(ui::F.small, ui::TEXT2, "Tamaño de la interfaz");
    float sc = a.lib.ui_scale; ImGui::SetNextItemWidth(-1);
    if (ImGui::SliderFloat("##scale", &sc, 0.8f, 1.6f, "%.2f×")) a.lib.ui_scale = sc;
    if (ImGui::IsItemDeactivatedAfterEdit()) { a.lib.saveSettings(); rebuild_fonts = true; }
    ui::vspace(10); ui::caption("Datos en este equipo"); ui::vspace(2);
    ui::textWrapped(ui::F.monoS, ui::TEXT2, a.lib.home);
    ui::text(ui::F.small, ui::TEXT3, "Descargas: " + humanBytes(a.lib.localBytes()));
    ui::endCard();
    ImGui::SameLine(0, gap);
    // ---- editor
    ui::beginCard("edit", ImVec2(rw, H), ui::BG2, 20);
    if (a.lib.machines.empty()) { ui::emptyState(ICON_FA_SERVER, "Sin máquinas", "Agrega una con el botón de la izquierda.", 60); ui::endCard(); ImGui::End(); ImGui::PopStyleVar(); ImGui::PopStyleColor(); return; }
    Machine& m = a.lib.machines[a.set_machine];
    auto cp = [](char* dst, size_t n, const std::string& s) { std::snprintf(dst, n, "%s", s.c_str()); };
    if (a.e_loaded != a.set_machine) {
        cp(a.e_name, sizeof a.e_name, m.name); cp(a.e_host, sizeof a.e_host, m.host); cp(a.e_user, sizeof a.e_user, m.user); cp(a.e_root, sizeof a.e_root, m.root);
        cp(a.e_runs, sizeof a.e_runs, m.runs_dir); cp(a.e_py, sizeof a.e_py, m.python); a.e_kind = m.kind == "local" ? 1 : 0; a.e_port = m.port; a.e_loaded = a.set_machine; a.test_job.reset();
    }
    ui::text(ui::F.h2, ui::TEXT, m.name); ui::vspace(4);
    const float fw = std::min(rw - ui::px(40), ui::px(560)), half = (fw - ui::px(12)) / 2;
    // Campos en filas de una o dos columnas, con posición explícita (así los rótulos quedan a la misma altura)
    const float row_h = ui::px(62);
    auto field = [&](int colx, const char* label, const char* id, char* buf, size_t n, float w, const char* hint = "") {
        const ImVec2 p = ImGui::GetCursorScreenPos(); const float x = p.x + (colx ? half + ui::px(12) : 0.f);
        ui::drawText(ImGui::GetWindowDrawList(), ui::F.tiny, ImVec2(x, p.y), ui::hex(ui::TEXT3), label);
        ImGui::SetCursorScreenPos(ImVec2(x, p.y + ui::px(18))); ImGui::SetNextItemWidth(w); ImGui::InputTextWithHint(id, hint, buf, n);
        ImGui::SetCursorScreenPos(p);
    };
    auto endRow = [&]() { const ImVec2 p = ImGui::GetCursorScreenPos(); ImGui::SetCursorScreenPos(ImVec2(p.x, p.y + row_h)); ImGui::Dummy(ImVec2(fw, 0)); };
    static const char* kinds[] = {"Otra máquina (SSH)", "Carpeta de este equipo"};
    ui::caption("Tipo"); ui::segmented("kind", kinds, 2, &a.e_kind); ui::vspace(6);
    field(0, "Nombre en la app", "##name", a.e_name, sizeof a.e_name, half);
    if (a.e_kind == 0) field(1, "Máquina (nombre, IP o alias de ~/.ssh/config)", "##host", a.e_host, sizeof a.e_host, half, "mullo.ejemplo.cl");
    endRow();
    if (a.e_kind == 0) {
        field(0, "Usuario (vacío = el de ~/.ssh/config)", "##user", a.e_user, sizeof a.e_user, half);
        { const ImVec2 p = ImGui::GetCursorScreenPos(); const float x = p.x + half + ui::px(12);
          ui::drawText(ImGui::GetWindowDrawList(), ui::F.tiny, ImVec2(x, p.y), ui::hex(ui::TEXT3), "Puerto (0 = el de siempre)");
          ImGui::SetCursorScreenPos(ImVec2(x, p.y + ui::px(18))); ImGui::SetNextItemWidth(half); ImGui::InputInt("##port", &a.e_port, 0); ImGui::SetCursorScreenPos(p); }
        endRow();
    }
    field(0, "Carpeta neat-snn del proyecto en esa máquina", "##root", a.e_root, sizeof a.e_root, fw, "~/aoSNN/neat-snn"); endRow();
    field(0, "Carpeta de corridas (dentro de la anterior)", "##runs", a.e_runs, sizeof a.e_runs, half, "runs_cluster");
    field(1, "Python", "##py", a.e_py, sizeof a.e_py, half, "python3"); endRow();
    ui::vspace(8);
    auto apply = [&]() {
        const std::string old = m.name;
        m.name = a.e_name[0] ? a.e_name : old; m.kind = a.e_kind == 1 ? "local" : "ssh"; m.host = a.e_host; m.user = a.e_user; m.port = std::max(0, a.e_port);
        m.root = a.e_root[0] ? a.e_root : "~/aoSNN/neat-snn"; m.runs_dir = a.e_runs[0] ? a.e_runs : "runs_cluster"; m.python = a.e_py[0] ? a.e_py : "python3";
        a.lib.saveSettings(); a.lib.reloadAll();
    };
    if (ui::button("save", "Guardar", ui::BtnPrimary, ICON_FA_CHECK, ui::px(110), true, ui::px(32))) { apply(); a.toast("Máquina guardada", 3); }
    ImGui::SameLine(0, ui::px(8));
    if (ui::button("test", "Probar conexión", ui::BtnSecondary, ICON_FA_PLUG, ui::px(160), !a.test_job || a.test_job->finished(), ui::px(32))) { apply(); a.test_job = a.lib.test(m.name); }
    ImGui::SameLine(0, ui::px(8));
    bool en = m.enabled; if (ImGui::Checkbox("activa", &en)) { m.enabled = en; a.lib.saveSettings(); a.lib.reloadAll(); }
    ImGui::SameLine(fw - ui::px(96));
    if (ui::button("del", "Quitar", ui::BtnDanger, ICON_FA_TRASH, ui::px(96), true, ui::px(32))) { a.lib.machines.erase(a.lib.machines.begin() + a.set_machine); a.e_loaded = -1; a.set_machine = 0; a.lib.saveSettings(); a.lib.reloadAll(); ui::endCard(); ImGui::End(); ImGui::PopStyleVar(); ImGui::PopStyleColor(); return; }
    ui::vspace(4);
    if (a.test_job) {
        const int st = a.test_job->state.load();
        ImGui::PushTextWrapPos(ImGui::GetCursorPosX() + fw);
        if (st == Job::Ok) ui::banner("Conexión correcta: " + a.test_job->step() + ". Ya puedes pulsar Actualizar.", 3);
        else if (st == Job::Failed) { ui::banner(friendlyError(a.test_job->error()), 2); ui::text(ui::F.monoS, ui::TEXT3, ui::ellipsize(ui::F.monoS, a.test_job->error().substr(0, a.test_job->error().find('\n')), fw)); }
        else ui::banner("Probando la conexión…", 0);
        ImGui::PopTextWrapPos();
    }
    if (a.e_kind == 0) {
        ui::vspace(10); ui::sectionTitle("Configurar acceso", "una sola vez por máquina");
        ImGui::PushTextWrapPos(ImGui::GetCursorPosX() + fw);
        ui::textWrapped(ui::F.small, ui::TEXT2, "evoviz nunca pide ni guarda contraseñas: entra con la llave SSH de este equipo. Si \"Probar conexión\" dice que no está autorizado, corre estos dos comandos en una terminal (el segundo pide tu contraseña de la máquina, por última vez):");
        ImGui::PopTextWrapPos(); ui::vspace(2);
        const std::string dest = std::string(a.e_user[0] ? std::string(a.e_user) + "@" : "") + a.e_host;
        ImGui::PushItemWidth(fw); ImGui::BeginChild("cmds", ImVec2(fw, ui::px(84)), false, ImGuiWindowFlags_NoScrollbar);
        copyRow("c1", "[ -f ~/.ssh/id_ed25519 ] || ssh-keygen -t ed25519 -N '' -f ~/.ssh/id_ed25519");
        copyRow("c2", "ssh-copy-id " + std::string(a.e_port > 0 ? "-p " + std::to_string(a.e_port) + " " : "") + dest);
        ImGui::EndChild(); ImGui::PopItemWidth();
        ImGui::PushTextWrapPos(ImGui::GetCursorPosX() + fw);
        ui::textWrapped(ui::F.small, ui::TEXT3, "Si entras por VPN o por una máquina intermedia, configúralo en ~/.ssh/config (ProxyJump) y pon aquí el alias: la app lo usa tal cual.");
        ImGui::PopTextWrapPos();
    }
    ui::endCard();
    ImGui::End(); ImGui::PopStyleVar(); ImGui::PopStyleColor();
}
