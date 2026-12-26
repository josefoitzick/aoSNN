#include "tesis.hpp"
#include "proc.hpp"
#include <algorithm>
#include <cctype>
#include <cerrno>
#include <cstdlib>
#include <cstring>
#include <ctime>
#include <fcntl.h>
#include <filesystem>
#include <fstream>
#include <functional>
#include <iterator>
#include <spawn.h>
#include <sys/file.h>
#include <sys/wait.h>
#include <thread>
#include <unistd.h>

extern char** environ;
namespace fs = std::filesystem;

namespace evoviz {

bool NO_EXTERNAL = false;

static std::string fromEnv(const char* name, const fs::path& otherwise) {
    const char* e = std::getenv(name);
    return e && *e ? std::string(e) : otherwise.lexically_normal().string();
}
std::string tesisDir() { return fromEnv("EVOVIZ_TESIS", fs::path(EVOVIZ_DIR) / "tesis"); }
std::string informeDir() { return fromEnv("EVOVIZ_INFORME", fs::path(EVOVIZ_DIR) / ".." / ".." / "informe_tesis"); }

static bool readText(const std::string& path, std::string& out) {
    std::ifstream f(path, std::ios::binary);
    if (!f) return false;
    out.assign(std::istreambuf_iterator<char>(f), std::istreambuf_iterator<char>());
    return true;
}

long long fileStamp(const std::string& path) {
    std::error_code ec;
    const auto t = fs::last_write_time(path, ec);
    if (ec) return 0;
    const auto size = fs::file_size(path, ec);
    const auto when = static_cast<unsigned long long>(t.time_since_epoch().count());             // sin signo: da la vuelta en vez de desbordarse
    const auto v = static_cast<long long>(when * 31 + (ec ? 0 : static_cast<unsigned long long>(size)));
    return v ? v : 1;
}

// ---------------------------------------------------------------- leer tesis.json

// Los campos se leen con tolerancia: lo que falta queda vacío, y un número vale donde se esperaba un texto
static std::string exact(const Json& j) {
    if (j.type == Json::Str) return j.s;
    return j.type == Json::Num ? j.dump() : std::string();
}
// Lo mismo, sin las líneas vacías del comienzo ni los espacios del final
static std::string text(const Json& j) {
    const std::string s = exact(j);
    const size_t a = s.find_first_not_of("\r\n"), b = s.find_last_not_of(" \t\r\n");
    return b == std::string::npos ? std::string() : s.substr(a, b - a + 1);
}
static int whole(const Json& j, int otherwise = 0) {
    if (j.type == Json::Num) return j.i();
    char* end = nullptr;
    const long v = std::strtol(j.s.c_str(), &end, 10);
    return j.type == Json::Str && end != j.s.c_str() ? static_cast<int>(v) : otherwise;
}
static std::vector<std::string> texts(const Json& j) {
    std::vector<std::string> v;
    for (size_t i = 0; i < j.size() && j.isArr(); i++) if (const std::string t = text(j.at(i)); !t.empty()) v.push_back(t);
    if (j.type == Json::Str && !j.s.empty()) v.push_back(j.s);
    return v;
}

static TsKind kindOf(const std::string& s) {
    if (s == "figura") return TsKind::Figure;
    if (s == "tabla") return TsKind::Table;
    if (s == "diagrama") return TsKind::Diagram;
    if (s == "formula") return TsKind::Formula;
    if (s == "operador") return TsKind::Operator;
    if (s == "pregunta") return TsKind::Question;
    return TsKind::Text;
}
static TsState stateOf(const std::string& s) {
    if (s == "listo") return TsState::Ready;
    if (s == "en_curso") return TsState::Running;
    if (s == "falta") return TsState::Missing;
    return TsState::Draft;                                                  // si no se sabe, no se da por listo
}
const char* kindName(TsKind k) {
    static const char* names[] = {"Figura", "Tabla", "Diagrama", "Fórmula", "Texto", "Operador", "Pregunta"};
    return names[static_cast<int>(k)];
}

std::string label(const TsItem& it) {
    return it.number.empty() ? kindName(it.kind) : (it.kind == TsKind::Table ? "Tabla " : "Figura ") + it.number;
}
const char* stateName(TsState s) {
    static const char* names[] = {"Listo", "En curso", "Borrador", "Falta"};
    return names[static_cast<int>(s)];
}

static TsTable tableOf(const Json& j) {
    TsTable t;
    t.align = text(j["alinea"]); t.note = text(j["nota"]); t.latex = text(j["latex"]); t.markdown = text(j["markdown"]);
    for (size_t i = 0; i < j["columnas"].size(); i++) t.columns.push_back(text(j["columnas"].at(i)));
    for (size_t i = 0; i < j["filas"].size(); i++) {
        std::vector<std::string> row;
        for (size_t k = 0; k < j["filas"].at(i).size(); k++) row.push_back(text(j["filas"].at(i).at(k)));
        t.rows.push_back(std::move(row));
    }
    for (size_t i = 0; i < j["destaca"].size(); i++) t.bold.insert(whole(j["destaca"].at(i), -1));
    return t;
}
static TsLink linkOf(const Json& j) {
    TsLink l;
    const std::string kind = text(j["tipo"]);
    l.kind = kind == "explicar" ? TsLink::Story : kind == "casilla" ? TsLink::Cell : kind == "carpeta" ? TsLink::Folder : TsLink::None;
    l.text = text(j["texto"]); l.robot = text(j["robot"]); l.question = whole(j["pregunta"]);
    l.path = whole(j["camino"]); l.phase = whole(j["fase"], -1); l.kase = whole(j["caso"]); l.mix = whole(j["mezcla"]);
    l.folder = text(j["carpeta"]); l.env = text(j["env"]); l.arms = texts(j["brazos"]);
    return l;
}
static std::vector<TsBlock> blocksOf(const Json& j) {
    std::vector<TsBlock> v;
    for (size_t i = 0; i < j.size(); i++) {
        TsBlock b{text(j.at(i)["titulo"]), text(j.at(i)["texto"])};
        if (!b.text.empty()) v.push_back(std::move(b));
    }
    return v;
}
static TsItem itemOf(const Json& j) {
    TsItem e;
    e.id = text(j["id"]); e.chapter = text(j["capitulo"]); e.number = text(j["numero"]);
    e.kind = kindOf(text(j["tipo"])); e.state = stateOf(text(j["estado"]));
    e.title = text(j["titulo"]); e.brief = text(j["corto"]);
    if (e.title.empty()) e.title = e.brief.empty() ? e.id : e.brief;
    if (e.brief.empty()) e.brief = e.title;
    e.answer = text(j["respuesta"]); e.updated = text(j["actualizado"]);
    if (e.state != TsState::Ready) e.due = text(j["llega"]);                                      // lo que ya está listo no tiene nada que esperar
    e.chart = text(j["grafico"]); e.caption = text(j["pie"]); e.latex = text(j["latex"]); e.runs = text(j["corridas"]); e.section = text(j["seccion"]);
    e.has_fig = j["figura"].isObj();
    e.fig_w = whole(j["figura"]["ancho"]); e.fig_h = whole(j["figura"]["alto"]); e.fig_print = text(j["figura"]["huella"]);
    e.blocks = blocksOf(j["bloques"]);
    for (size_t i = 0; i < j["numeros"].size(); i++) {
        const Json& n = j["numeros"].at(i);
        e.numbers.push_back({text(n["nombre"]), text(n["valor"]), text(n["ic"]), text(n["n"]), text(n["fuente"]), text(n["llega"])});
    }
    e.yes = texts(j["si"]); e.no = texts(j["no"]); e.careful = texts(j["ojo"]);
    e.data = texts(j["datos"]); e.tags = texts(j["etiquetas"]); e.related = texts(j["relacionados"]);
    e.table = tableOf(j["tabla"]); e.link = linkOf(j["ver"]);
    const Json& f = j["archivos"];
    e.files = {text(f["pdf"]), text(f["svg"]), text(f["png"]), text(f["html"]), text(f["tex"]), text(f["csv"]), text(f["md"])};
    e.print = std::hash<std::string>()(j.dump());
    return e;
}

// Los signos que no son del español corriente, una vez cada uno
static std::string rareSigns(const std::string& s) {
    std::set<std::string> seen;
    for (size_t i = 0; i < s.size();) {
        const unsigned char c = static_cast<unsigned char>(s[i]);
        const size_t n = c < 0x80 ? 1 : c < 0xE0 ? 2 : c < 0xF0 ? 3 : 4;
        if (n > 1 && n < 4 && i + n <= s.size()) seen.insert(s.substr(i, n));
        i += n;
    }
    std::string out;
    for (auto& g : seen) out += g;
    return out;
}

bool Tesis::load(const std::string& file, std::string& err) {
    std::string raw, why;
    if (!readText(file, raw)) { err = "No existe " + file; return false; }
    const Json j = Json::parse(raw, &why);
    if (!j.isObj()) { err = raw.empty() ? "tesis.json está vacío" : "tesis.json no se puede leer: " + (why.empty() ? "no es un objeto" : why); return false; }

    Tesis t;
    t.date = text(j["fecha"]); t.title = text(j["titulo"]); t.main = text(j["principal"]); t.phrases = texts(j["frases"]); t.signs = rareSigns(raw);
    const Json& f = j["archivos"];                                                       // antes no venía, y la página ya estaba
    t.page = f.isObj() ? text(f["pagina"]) : "todo.html"; t.word = text(f["word"]); t.overleaf = text(f["overleaf"]);
    for (size_t i = 0; i < j["capitulos"].size(); i++) {
        const Json& c = j["capitulos"].at(i);
        TsChapter q{text(c["id"]), text(c["numero"]), text(c["nombre"]), text(c["detalle"]), text(c["grupo"]) == "apoyo", texts(c["previstos"]),
                    text(c["archivos"]["word"])};
        if (q.name.empty()) q.name = q.id;
        if (!q.id.empty() && !t.chapter(q.id)) t.chapters.push_back(std::move(q));
    }
    for (size_t i = 0; i < j["elementos"].size(); i++) {
        TsItem e = itemOf(j["elementos"].at(i));
        if (e.id.empty() || t.find(e.id)) continue;                                      // sin id no se puede abrir; repetido, vale el primero
        if (!t.chapter(e.chapter)) {                                                     // de un capítulo que no está en la lista: que no se pierda
            if (e.chapter.empty()) e.chapter = "otros";
            if (!t.chapter(e.chapter)) t.chapters.push_back({e.chapter, "", e.chapter == "otros" ? "Otros" : e.chapter, "", true, {}, ""});
        }
        t.items.push_back(std::move(e));
    }
    for (size_t i = 0; i < j["calendario"].size(); i++) {
        const Json& c = j["calendario"].at(i);
        t.dues.push_back({text(c["que"]), text(c["cuando"]), text(c["estado"]), texts(c["elementos"])});
    }
    for (size_t i = 0; i < j["glosario"].size(); i++) {
        const Json& c = j["glosario"].at(i);
        t.terms.push_back({text(c["termino"]), text(c["definicion"]), texts(c["elementos"])});
    }
    for (size_t i = 0; i < j["referencias"].size(); i++) {
        const Json& c = j["referencias"].at(i);
        t.refs.push_back({text(c["clave"]), text(c["corta"]), text(c["texto"]), text(c["para_que"]), text(c["bib"]), text(c["enlace"])});
    }
    if (t.chapters.empty() && t.items.empty()) { err = "tesis.json todavía no tiene capítulos ni elementos"; return false; }
    *this = std::move(t);
    return true;
}

const TsItem* Tesis::find(const std::string& id) const { for (auto& e : items) if (e.id == id) return &e; return nullptr; }
const TsChapter* Tesis::chapter(const std::string& id) const { for (auto& c : chapters) if (c.id == id) return &c; return nullptr; }
std::vector<const TsItem*> Tesis::of(const std::string& id) const {
    std::vector<const TsItem*> v;
    for (auto& e : items) if (e.chapter == id) v.push_back(&e);
    return v;
}

// El texto de la ficha tal como se lee: título, respuesta, bloques y listas
std::string TsItem::plain() const {
    std::string s = title + "\n";
    if (!answer.empty()) s += "\n" + answer + "\n";
    for (auto& b : blocks) s += "\n" + (b.title.empty() ? "" : b.title + "\n") + b.text + "\n";
    auto list = [&](const char* name, const std::vector<std::string>& v) {
        if (v.empty()) return;
        s += std::string("\n") + name + "\n";
        for (auto& x : v) s += "- " + x + "\n";
    };
    list("Se puede escribir", yes); list("No se puede escribir", no); list("Ojo", careful);
    return s;
}

// ---------------------------------------------------------------- tablas como texto

size_t TsTable::width() const {
    size_t n = columns.size();
    for (auto& r : rows) n = std::max(n, r.size());
    return n;
}
const std::string& TsTable::cell(size_t row, size_t col) const {
    static const std::string none;
    return row < rows.size() && col < rows[row].size() ? rows[row][col] : none;
}
char TsTable::alignOf(size_t col) const { return col < align.size() && (align[col] == 'r' || align[col] == 'c') ? align[col] : 'l'; }

static std::string oneLine(std::string s) { for (char& c : s) if (c == '\n' || c == '\t' || c == '\r') c = ' '; return s; }
static std::string escapeLatex(const std::string& s) {
    std::string out;
    for (char c : oneLine(s)) {
        if (std::strchr("&%$#_{}", c)) { out += '\\'; out += c; }
        else if (c == '\\') out += "\\textbackslash{}";
        else if (c == '~') out += "\\textasciitilde{}";
        else if (c == '^') out += "\\textasciicircum{}";
        else out += c;
    }
    return out;
}
static std::string escapeMarkdown(const std::string& s) { std::string out; for (char c : oneLine(s)) { if (c == '|') out += '\\'; out += c; } return out; }

// Una fila con sus separadores; `f` prepara cada celda
static std::string joinRow(const TsTable& t, int row, const char* sep, std::string (*f)(const std::string&)) {
    std::string s;
    for (size_t c = 0; c < t.width(); c++) {
        if (c) s += sep;
        s += f(row < 0 ? (c < t.columns.size() ? t.columns[c] : std::string()) : t.cell(static_cast<size_t>(row), c));
    }
    return s;
}
static std::string plainCell(const std::string& s) { return oneLine(s); }

std::string TsTable::tsv() const {
    std::string s;
    for (int r = columns.empty() ? 0 : -1; r < static_cast<int>(rows.size()); r++) s += joinRow(*this, r, "\t", plainCell) + "\n";
    return s;
}
std::string TsTable::asLatex() const {
    if (!latex.empty()) return latex;
    std::string s = "\\begin{tabular}{";
    for (size_t c = 0; c < width(); c++) s += alignOf(c);
    s += "}\n\\hline\n";
    if (!columns.empty()) s += joinRow(*this, -1, " & ", escapeLatex) + " \\\\\n\\hline\n";
    for (size_t r = 0; r < rows.size(); r++) s += joinRow(*this, static_cast<int>(r), " & ", escapeLatex) + " \\\\\n";
    return s + "\\hline\n\\end{tabular}\n";
}
std::string TsTable::asMarkdown() const {
    if (!markdown.empty()) return markdown;
    std::string s = "| " + joinRow(*this, -1, " | ", escapeMarkdown) + " |\n|";
    for (size_t c = 0; c < width(); c++) s += alignOf(c) == 'r' ? "--:|" : alignOf(c) == 'c' ? ":-:|" : ":--|";
    s += "\n";
    for (size_t r = 0; r < rows.size(); r++) s += "| " + joinRow(*this, static_cast<int>(r), " | ", escapeMarkdown) + " |\n";
    return s;
}

// ---------------------------------------------------------------- lo que escribe la app: leer y escribir sin perder nada

static std::string now(const char* format) {
    const std::time_t t = std::time(nullptr);
    std::tm tm{}; char b[32];
    localtime_r(&t, &tm); std::strftime(b, sizeof b, format, &tm);
    return b;
}

bool OwnFile::read(Json& root, std::string& err) const {
    std::string raw; std::error_code ec;
    root = Json::object();
    const bool there = fs::exists(path, ec);
    if (ec) { err = ec.message(); return false; }                              // no se sabe si hay algo: no darlo por vacío
    if (!there) return true;
    if (!readText(path, raw)) { err = "no se puede abrir"; return false; }
    Json j = Json::parse(raw, &err);
    if (!j.isObj()) { if (err.empty()) err = "no es un objeto"; return false; }
    root = std::move(j);
    return true;
}
// Para escribir encima: si no se puede leer, no se pisa sin guardar antes una copia
bool OwnFile::readToWrite(Json& root, const std::string& unsaved, std::string& notice) const {
    std::string err; notice.clear();
    if (!read(root, err)) {
        const fs::path p(path); const std::string name = p.filename().string();
        const std::string aside = (p.parent_path() / (p.stem().string() + "_ilegible_" + now("%Y-%m-%d_%H%M%S") + ".json")).string();
        std::error_code ec;
        fs::copy_file(p, aside, fs::copy_options::overwrite_existing, ec);
        if (ec) { notice = name + " no se puede leer (" + err + ") ni copiar: " + unsaved; return false; }
        notice = name + " no se podía leer. Quedó una copia en " + aside;
        root = Json::object();
    }
    if (!root.has("version")) root.set("version", 1);
    return true;
}
// El turno para leer, cambiar y escribir: con dos ventanas abiertas, la otra espera a que ésta termine. Se cierra la carpeta con llave, que no deja otro archivo
class Turn {
public:
    explicit Turn(const std::string& path) : fd(::open(fs::path(path).parent_path().c_str(), O_RDONLY | O_DIRECTORY | O_CLOEXEC)) { if (fd >= 0) flock(fd, LOCK_EX); }
    ~Turn() { if (fd >= 0) ::close(fd); }
    Turn(const Turn&) = delete;
    Turn& operator=(const Turn&) = delete;
private:
    int fd;
};
// Por qué no se pudo escribir, dicho para el autor
static std::string diskError() {
    const int e = errno;
    return e == EACCES || e == EPERM || e == EROFS ? "no hay permiso para escribir en esa carpeta" : e == ENOSPC || e == EDQUOT ? "el disco está lleno" : std::strerror(e);
}
// Escribe todo o nada: a un archivo temporal, asegurado en el disco, y recién entonces ocupa el lugar del anterior
static bool writeSafely(const std::string& path, const std::string& body, std::string& err) {
    std::error_code ec;
    fs::create_directories(fs::path(path).parent_path(), ec);
    const std::string tmp = path + ".tmp";
    std::FILE* f = std::fopen(tmp.c_str(), "wb");
    if (!f) { err = diskError(); return false; }
    bool ok = std::fwrite(body.data(), 1, body.size(), f) == body.size() && std::fflush(f) == 0 && fsync(fileno(f)) == 0;
    if (!ok) err = diskError();
    if (std::fclose(f) != 0 && ok) { err = diskError(); ok = false; }
    if (ok && std::rename(tmp.c_str(), path.c_str()) != 0) { err = diskError(); ok = false; }
    if (!ok) std::remove(tmp.c_str());
    return ok;
}

// ---------------------------------------------------------------- notas

static const char* PROGRESS[] = {"sin_usar", "borrador", "escrito"};

static std::map<std::string, TsNote> notesIn(const Json& root) {
    std::map<std::string, TsNote> all;
    for (auto& kv : root["elementos"].o) {
        TsNote& n = all[kv.first];
        n.text = exact(kv.second["nota"]); n.date = text(kv.second["fecha"]);
        for (int k = 0; k < 3; k++) if (text(kv.second["avance"]) == PROGRESS[k]) n.progress = k;
    }
    return all;
}
// Lo de aquí con lo que otra ventana guardó entretanto: vale lo que cambió cada una. Si las dos cambiaron el texto, quedan los dos
static TsNote joined(const TsNote& before, const TsNote& mine, const TsNote& there, bool& both) {
    TsNote n = mine;
    if (mine.progress == before.progress) n.progress = there.progress;
    if (mine.text == before.text) n.text = there.text;
    else if (there.text != before.text && there.text != mine.text && !there.text.empty()) { n.text = there.text + (mine.text.empty() ? "" : "\n\n") + mine.text; both = true; }
    return n;
}

bool Notes::open(const std::string& file, std::string& err) {
    path = file; notes.clear(); disk.clear(); touched.clear(); stamp = -1; lost = false;
    Json root;
    if (!read(root, err)) return false;
    poll();
    return true;
}
bool Notes::poll() {
    const long long s = fileStamp(path);
    if (!touched.empty() || s == stamp || vanished(s, !notes.empty())) return false;                   // con algo sin guardar no se lee: save() lo junta
    Json root; std::string err;
    if (!read(root, err)) return false;               // a medio escribir: se vuelve a mirar después
    stamp = s; notes = disk = notesIn(root);
    return true;
}
const TsNote& Notes::at(const std::string& id) const {
    static const TsNote none;
    const auto it = notes.find(id);
    return it == notes.end() ? none : it->second;
}
void Notes::setProgress(const std::string& id, int p) {
    if (at(id).progress == p) return;
    notes[id].progress = std::max(0, std::min(2, p)); touched.insert(id);
}
void Notes::setText(const std::string& id, const std::string& t) {
    if (at(id).text == t) return;
    notes[id].text = t; touched.insert(id);
}
bool Notes::save(std::string& notice) {
    if (!dirty()) return true;
    const Turn turn(path); Json root; std::string err; bool both = false;
    vanished(fileStamp(path), !notes.empty());
    if (!readToWrite(root, "las notas de ahora siguen sin guardar", notice)) return false;
    Json all = root["elementos"].isObj() ? root["elementos"] : Json::object();
    const std::map<std::string, TsNote> there = notesIn(root); std::set<std::string> out = touched;
    for (auto& id : touched) {
        if (there.count(id)) { notes[id] = joined(disk[id], notes[id], there.at(id), both); disk[id] = there.at(id); }
        notes[id].date = now("%Y-%m-%d %H:%M");
    }
    if (lost || !notice.empty()) for (auto& kv : notes) out.insert(kv.first);                  // se dañó o desapareció con la app abierta: se escribe todo lo leído
    for (auto& id : out) {
        const TsNote& n = notes[id];
        Json e = all[id].isObj() ? all[id] : Json::object();
        e.set("avance", PROGRESS[n.progress]).set("nota", n.text).set("fecha", n.date);
        all.set(id, std::move(e));
    }
    root.set("elementos", std::move(all));
    if (!writeSafely(path, root.dump(2) + "\n", err)) { notice = "No se pudieron guardar las notas: " + err; return false; }
    if (both) notice = "En otra ventana se había escrito en la misma nota: quedaron los dos textos";
    for (auto& id : out) disk[id] = notes[id];
    touched.clear(); stamp = -1; lost = false;
    poll();                                            // de paso, lo que haya cambiado otro programa
    return true;
}

// ---------------------------------------------------------------- lo que el autor se llevó

TsTaken takenFrom(const TsItem& it) {
    TsTaken t;
    t.answer = it.answer; t.caption = it.caption; t.latex = it.latex; t.blocks = it.blocks; t.yes = it.yes;
    t.figure = !it.has_fig ? "" : it.fig_print.empty() ? "?" : it.fig_print;
    t.table.columns = it.table.columns; t.table.rows = it.table.rows; t.table.note = it.table.note; t.table.align = it.table.align;
    return t;
}
static TsTaken takenOf(const Json& j) {
    TsTaken t;
    t.date = text(j["fecha"]); t.answer = text(j["respuesta"]); t.caption = text(j["pie"]); t.latex = text(j["latex"]); t.figure = text(j["figura"]);
    t.blocks = blocksOf(j["bloques"]); t.yes = texts(j["si"]); t.table = tableOf(j["tabla"]);
    return t;
}
static Json listOf(const std::vector<std::string>& v) { Json j = Json::array(); for (auto& s : v) j.push(s); return j; }
// `e`: lo que ya tenía el archivo de ese elemento. Lo que no conocemos se conserva; lo que quedó vacío no se escribe
static Json jsonOf(const TsTaken& t, const Json& before) {
    Json e = before.isObj() ? before : Json::object();
    auto put = [&](const char* key, bool any, Json v) { if (any) e.set(key, std::move(v)); else e.drop(key); };
    Json blocks = Json::array(), table = Json::object(), rows = Json::array();
    for (auto& b : t.blocks) { Json q = Json::object(); q.set("titulo", b.title).set("texto", b.text); blocks.push(std::move(q)); }
    for (auto& r : t.table.rows) rows.push(listOf(r));
    table.set("columnas", listOf(t.table.columns)).set("filas", std::move(rows)).set("nota", t.table.note);
    e.set("fecha", t.date);
    put("respuesta", !t.answer.empty(), t.answer); put("pie", !t.caption.empty(), t.caption); put("bloques", !t.blocks.empty(), std::move(blocks));
    put("si", !t.yes.empty(), listOf(t.yes)); put("tabla", !t.table.empty(), std::move(table)); put("latex", !t.latex.empty(), t.latex);
    put("figura", !t.figure.empty(), t.figure);
    return e;
}

bool Uses::open(const std::string& file, std::string& err) {
    path = file; taken.clear(); pending.clear(); stamp = -1; lost = false;
    Json root;
    if (!read(root, err)) return false;
    poll();
    return true;
}
bool Uses::poll() {
    const long long s = fileStamp(path);
    if (s == stamp || vanished(s, !taken.empty())) return false;
    Json root; std::string err;
    if (!read(root, err)) return false;
    stamp = s;
    std::map<std::string, TsTaken> fresh;
    for (auto& kv : root["elementos"].o) if (kv.second.isObj()) fresh[kv.first] = takenOf(kv.second);
    for (auto& kv : pending) {                         // lo que falta guardar, encima. Anotado en las dos partes, vale lo del archivo: fue antes
        if (kv.second == Want::Forget) fresh.erase(kv.first);
        else if (kv.second == Want::Renew || !fresh.count(kv.first)) fresh[kv.first] = taken[kv.first];
    }
    taken = std::move(fresh);
    return true;
}
const TsTaken* Uses::at(const std::string& id) const {
    const auto it = taken.find(id);
    return it == taken.end() ? nullptr : &it->second;
}
bool Uses::take(const TsItem& it) {
    if (taken.count(it.id)) return false;
    const auto was = pending.find(it.id);
    const bool gone = was != pending.end() && was->second == Want::Forget;       // borrado aquí y todavía en el archivo: ése ya no vale
    renew(it); pending[it.id] = gone ? Want::Renew : Want::Take;
    return true;
}
void Uses::renew(const TsItem& it) {
    TsTaken t = takenFrom(it);
    t.date = now("%Y-%m-%d %H:%M");
    put(it.id, std::move(t));
}
void Uses::put(const std::string& id, TsTaken t) { taken[id] = std::move(t); pending[id] = Want::Renew; }
void Uses::forget(const std::string& id) { if (taken.erase(id)) pending[id] = Want::Forget; }

bool Uses::save(std::string& notice) {
    if (!dirty()) return true;
    const Turn turn(path); Json root; std::string err;
    vanished(fileStamp(path), !taken.empty());
    if (!readToWrite(root, "lo que te llevaste sigue sin anotar", notice)) return false;
    Json all = root["elementos"].isObj() ? root["elementos"] : Json::object();
    if (lost || !notice.empty()) for (auto& kv : taken) pending.insert({kv.first, Want::Take});              // como en las notas
    for (auto& kv : pending) {                         // las mismas reglas que en poll()
        if (kv.second == Want::Forget) all.drop(kv.first);
        else if (kv.second == Want::Renew || !all[kv.first].isObj()) all.set(kv.first, jsonOf(taken[kv.first], all[kv.first]));
    }
    root.set("elementos", std::move(all));
    if (!writeSafely(path, root.dump(2) + "\n", err)) { notice = "No se pudo anotar lo que te llevaste: " + err; return false; }
    pending.clear(); stamp = -1; lost = false;
    poll();
    return true;
}

// ---------------------------------------------------------------- qué cambió desde que se lo llevó: los textos

// En una línea y con un solo espacio entre palabras: un salto de línea o un espacio que no se corta no cambian lo que dice un texto
static std::string flat(const std::string& s) {
    std::string out;
    for (size_t i = 0; i < s.size(); i++) {
        const bool fixed = s.compare(i, 2, "\xC2\xA0") == 0;
        if (fixed) i++;
        if (!fixed && !std::strchr(" \t\r\n", s[i])) out += s[i];
        else if (!out.empty() && out.back() != ' ') out += ' ';
    }
    if (!out.empty() && out.back() == ' ') out.pop_back();
    return out;
}
static std::vector<std::string> flatLines(const std::string& t) {
    std::vector<std::string> v;
    for (size_t i = 0, e; i <= t.size(); i = e + 1) { e = std::min(t.find('\n', i), t.size()); v.push_back(flat(t.substr(i, e - i))); }
    return v;
}
static bool endsWith(const std::string& s, size_t end, const char* what) {
    const size_t n = std::strlen(what);
    return end >= n && s.compare(end - n, n, what) == 0;
}
// ¿Termina una frase en el espacio `k` y empieza otra? Hay un punto antes y una mayúscula después. No cuentan la inicial de un nombre («J. Pérez», pero
// sí «10.4 m. En Hopper») ni el número con que empieza la frase («1. El voltaje»), que está en `from`
static bool phraseEnds(const std::string& s, size_t from, size_t k) {
    const std::string next = s.substr(k + 1, 3); const unsigned char c = next.empty() ? 0 : next[0], d = next.size() < 2 ? 0 : next[1];
    const bool accent = c == 0xC3 && d >= 0x80 && d <= 0x9E, sign = c == 0xC2 && (d == 0xBF || d == 0xA1 || d == 0xAB);                  // Á a Þ; ¿ ¡ «
    if (!std::isupper(c) && c != '"' && next != "“" && !accent && !sign) return false;
    size_t e = k;
    for (bool more = true; more;) {
        more = false;
        for (const char* close : {")", "\"", "»", "”"}) if (endsWith(s, e, close)) { e -= std::strlen(close); more = true; }
    }
    if (endsWith(s, e, "!") || endsWith(s, e, "?") || endsWith(s, e, "…")) return true;
    if (!endsWith(s, e, ".")) return false;
    const size_t space = s.rfind(' ', e - 1), b = space == std::string::npos || space < from ? from : space + 1;
    const std::string word = s.substr(b, e - 1 - b);
    const bool initial = word.size() == 1 && std::isupper(static_cast<unsigned char>(word[0]));
    return !initial && !(b == from && word.find_first_not_of("0123456789") == std::string::npos);
}
// Las frases de un texto, en orden. Los párrafos y las listas se arman igual que en la ficha (ui::article)
static std::vector<std::string> phrases(const std::string& t) {
    std::vector<std::string> parts, out; bool open = false;
    for (auto& line : flatLines(t)) {
        const bool item = line.compare(0, 2, "- ") == 0;
        if (line.empty()) { open = false; continue; }
        if (open && !item) parts.back() += " " + line; else parts.push_back(item ? line.substr(2) : line);
        open = true;
    }
    for (auto& p : parts) {
        size_t from = 0;
        for (size_t k = p.find(' '); k != std::string::npos; k = p.find(' ', k + 1))
            if (phraseEnds(p, from, k)) { out.push_back(p.substr(from, k - from)); from = k + 1; }
        out.push_back(p.substr(from));
    }
    return out;
}

static std::vector<std::string> sortedWords(const std::string& s) { std::vector<std::string> v = splitWords(s); std::sort(v.begin(), v.end()); return v; }
// Qué parte de sus palabras comparten dos frases, de 0 a 1. Desde KIN son la misma frase, cambiada
static const double KIN = 0.5;
static double alike(const std::vector<std::string>& a, const std::vector<std::string>& b) {
    std::vector<std::string> both;
    std::set_intersection(a.begin(), a.end(), b.begin(), b.end(), std::back_inserter(both));
    return a.empty() || b.empty() ? 0. : 2. * static_cast<double>(both.size()) / static_cast<double>(a.size() + b.size());
}

// Las palabras de una frase. Un número con los miles aparte es una sola, «37 551»: si cambió la mitad, cambió el número
static std::vector<std::string> wordsOf(const std::string& s) {
    static const char* digits = "0123456789"; std::vector<std::string> v;
    auto thousands = [](const std::string& t) {                                                            // «37», «(37» o «1 234»: le pueden seguir tres cifras
        const size_t a = t.find_first_of(digits);
        return a != std::string::npos && t.find_first_not_of("0123456789 ", a) == std::string::npos && std::min(t.find(' ', a), t.size()) - a <= 3;
    };
    for (auto& w : splitWords(s))
        if (!v.empty() && std::min(w.find_first_not_of(digits), w.size()) == 3 && thousands(v.back())) v.back() += " " + w; else v.push_back(w);
    return v;
}

// El antes y el ahora de una frase o de una casilla, con las palabras distintas marcadas. Si no se parecen en nada no se marca nada: es otra frase
static TsDiff against(const std::string& name, const std::string& a, const std::string& b) {
    const std::vector<std::string> x = wordsOf(a), y = wordsOf(b);
    if (alike(sortedWords(a), sortedWords(b)) < KIN) return {name, {{a, false}}, {{b, false}}};
    std::vector<std::vector<int>> n(x.size() + 1, std::vector<int>(y.size() + 1));                          // cuántas palabras comparten desde (i, j)
    for (size_t i = x.size(); i-- > 0;) for (size_t j = y.size(); j-- > 0;) n[i][j] = x[i] == y[j] ? n[i + 1][j + 1] + 1 : std::max(n[i + 1][j], n[i][j + 1]);
    auto put = [](TsPhrase& p, const std::string& word, bool changed) {
        if (p.empty() || p.back().changed != changed) p.push_back({word, changed}); else p.back().text += " " + word;
    };
    TsDiff d{name, {}, {}};
    for (size_t i = 0, j = 0; i < x.size() || j < y.size();) {
        if (i < x.size() && j < y.size() && x[i] == y[j]) { put(d.before, x[i++], false); put(d.now, y[j++], false); }
        else if (j == y.size() || (i < x.size() && n[i + 1][j] >= n[i][j + 1])) put(d.before, x[i++], true);
        else put(d.now, y[j++], true);
    }
    return d;
}

// Qué frases cambiaron. Se emparejan primero las iguales, estén donde estén, y después las más parecidas; la que queda sola es nueva o ya no está
static std::vector<TsDiff> phraseChanges(const std::vector<std::string>& a, const std::vector<std::string>& b) {
    struct Pair { double like; size_t apart, i, j; };
    std::vector<Pair> all; std::vector<int> from(b.size(), -1), to(a.size(), -1);
    auto join = [&](size_t i, size_t j) { if (to[i] < 0 && from[j] < 0) { to[i] = static_cast<int>(j); from[j] = static_cast<int>(i); } };
    for (size_t j = 0; j < b.size(); j++) for (size_t i = 0; i < a.size(); i++) if (a[i] == b[j]) join(i, j);
    for (size_t i = 0; i < a.size(); i++) for (size_t j = 0; j < b.size() && to[i] < 0; j++) {
        const double like = from[j] < 0 ? alike(sortedWords(a[i]), sortedWords(b[j])) : 0;
        if (like >= KIN || (a.size() == 1 && b.size() == 1)) all.push_back({like, i > j ? i - j : j - i, i, j});      // con una sola frase por lado, es ésa
    }
    std::sort(all.begin(), all.end(), [](const Pair& p, const Pair& q) {
        return p.like != q.like ? p.like > q.like : p.apart != q.apart ? p.apart < q.apart : p.i < q.i;
    });
    for (auto& p : all) join(p.i, p.j);
    std::vector<TsDiff> out;
    for (size_t j = 0; j < b.size(); j++) {
        if (from[j] < 0) out.push_back({"", {}, {{b[j], false}}});
        else if (a[from[j]] != b[j]) out.push_back(against("", a[from[j]], b[j]));
    }
    for (size_t i = 0; i < a.size(); i++) if (to[i] < 0) out.push_back({"", {{a[i], false}}, {}});
    return out;
}

static const char *WAS_NOT = "Cuando te lo llevaste no estaba.", *IS_NOT = "Ya no está.";

static void textPart(TsChanges& out, const std::string& name, const std::string& brief, const std::vector<std::string>& was,
                     const std::vector<std::string>& now) {
    if (was == now) return;
    TsPart p{name, brief, was.empty() ? WAS_NOT : now.empty() ? IS_NOT : "", {}};
    if (p.note.empty()) p.diffs = phraseChanges(was, now);
    if (p.note.empty() && p.diffs.empty()) p.note = "Son las mismas frases, en otro orden.";
    out.parts.push_back(std::move(p));
}

// ---------------------------------------------------------------- qué cambió desde que se lo llevó: la tabla

// Cómo se llama cada columna, para decir qué casilla cambió. Si los títulos vienen agrupados («Hopper (m): AP», «Optuna», «Walker2d (m): AP», «Optuna»)
// el grupo vale hasta el próximo: «Hopper (m), Optuna». Sin grupos, el que se repite se nombra con el anterior («Hopper (m), Fracasan») y el vacío toma
// su nombre
static std::vector<std::string> columnNames(const TsTable& t) {
    std::vector<std::string> titles, out; std::string group, single; int groups = 0;
    for (size_t c = 0; c < t.width(); c++) {
        titles.push_back(c < t.columns.size() ? flat(t.columns[c]) : "");
        groups += titles.back().find(": ") != std::string::npos;
    }
    for (auto& s : titles) {
        const size_t colon = groups > 1 ? s.find(": ") : std::string::npos; const bool again = std::count(titles.begin(), titles.end(), s) > 1;
        if (colon != std::string::npos) group = s.substr(0, colon);
        if (s.empty()) out.push_back(out.empty() ? "" : out.back());
        else if (colon != std::string::npos) out.push_back(group + ", " + s.substr(colon + 2));
        else out.push_back(!group.empty() ? group + ", " + s : again && !single.empty() ? single + ", " + s : s);
        if (!again) single = s;
    }
    return out;
}
// El nombre de cada fila con las columnas `by`: con una, la de cada fila; con varias, juntas, y en una celda vacía vale la de arriba. A un número solo se
// le pone delante el título («N.º 56»). false: esas columnas no distinguen a las filas
static bool rowNames(const TsTable& t, const std::vector<size_t>& by, std::vector<std::string>& out) {
    std::vector<std::string> last(by.size()); std::set<std::string> seen;
    out.clear();
    for (size_t r = 0; r < t.rows.size(); r++) {
        std::string name;
        for (size_t k = 0; k < by.size(); k++) {
            std::string s = flat(t.cell(r, by[k]));
            if (s.empty() && by.size() == 1) return false;
            if (!s.empty() && s.find_first_not_of("0123456789.,") == std::string::npos && by[k] < t.columns.size()) s = flat(t.columns[by[k]] + " " + s);
            if (!s.empty()) { last[k] = s; std::fill(last.begin() + static_cast<long>(k) + 1, last.end(), ""); }
            if (!last[k].empty()) name += (name.empty() ? "" : ", ") + last[k];
        }
        if (!seen.insert(name).second) return false;
        out.push_back(name);
    }
    return true;
}
static int indexOf(const std::vector<std::string>& v, const std::string& s) {
    const auto it = std::find(v.begin(), v.end(), s);
    return it == v.end() ? -1 : static_cast<int>(it - v.begin());
}
// «A», «B» y «C»; si son muchas, las primeras y cuántas quedan
static std::string quoted(const std::vector<std::string>& v) {
    std::string s; const size_t n = v.size() > 5 ? 4 : v.size();
    for (size_t i = 0; i < n; i++) s += (i == 0 ? "" : i + 1 == v.size() ? " y " : ", ") + ("«" + v[i] + "»");
    return n < v.size() ? s + " y " + std::to_string(v.size() - n) + " más" : s;
}
// Qué filas o qué columnas hay de más y de menos, y si las que siguen van en otro orden
static std::string shapeNote(const std::vector<std::string>& was, const std::vector<std::string>& now, const std::string& one, const std::string& many) {
    std::vector<std::string> fresh, gone, a, b; std::string s;
    for (auto& x : now) (indexOf(was, x) < 0 ? fresh : b).push_back(x);
    for (auto& x : was) (indexOf(now, x) < 0 ? gone : a).push_back(x);
    if (!fresh.empty()) s += " Hay " + (fresh.size() == 1 ? "una " + one + " nueva: " : many + " nuevas: ") + quoted(fresh) + ".";
    if (!gone.empty()) s += (gone.size() == 1 ? " Ya no está la " + one : " Ya no están las " + many) + " " + quoted(gone) + ".";
    if (a != b) s += " Las " + many + " van en otro orden.";
    return s;
}

// ¿Cambió un número, o un texto que trae alguno? Un número tiene al menos tantas cifras como letras («13.6 m», «0 de 50») o todavía no está («pendiente», «–»)
static bool isNumber(const std::string& before, const std::string& now) {
    int found = 0;
    for (auto* s : {&before, &now}) {
        const auto digits = std::count_if(s->begin(), s->end(), [](unsigned char c) { return std::isdigit(c) != 0; });
        const auto letters = std::count_if(s->begin(), s->end(), [](unsigned char c) { return std::isalpha(c) != 0; });
        if (digits < letters && *s != "pendiente") return false;
        found += digits > 0;
    }
    return found > 0;
}

static void tablePart(TsChanges& out, const TsTable& a, const TsTable& b) {
    if (a.empty() && b.empty()) return;
    TsPart p{"La tabla", "la tabla", a.empty() ? WAS_NOT : b.empty() ? IS_NOT : "", {}};
    if (!p.note.empty()) { out.parts.push_back(std::move(p)); return; }

    // Las filas se reconocen por su nombre, que está en columnas de texto (alineadas a la izquierda), las mismas en las dos tablas. Si no las distinguen, por
    // su lugar, y sólo si la forma es la misma
    const std::vector<std::string> ca = columnNames(a), cb = columnNames(b); std::vector<std::string> ra, rb; std::vector<size_t> by; bool named = false;
    auto columnOf = [&](size_t c) {                                                                         // cuál era en la tabla de antes; -1: no se sabe
        const bool one = std::count(ca.begin(), ca.end(), cb[c]) == 1 && std::count(cb.begin(), cb.end(), cb[c]) == 1;
        return ca == cb ? static_cast<int>(c) : one ? indexOf(ca, cb[c]) : -1;
    };
    for (const std::vector<size_t>& want : std::vector<std::vector<size_t>>{{0}, {1}, {0, 1}, {0, 2}, {1, 2}, {0, 1, 2}}) {
        std::vector<size_t> there; by = want;
        for (size_t c : want) if (c + 1 < cb.size() && b.alignOf(c) == 'l' && columnOf(c) >= 0) there.push_back(static_cast<size_t>(columnOf(c)));
        if ((named = there.size() == want.size() && rowNames(a, there, ra) && rowNames(b, by, rb))) break;
    }
    bool shape = ca != cb || (named ? ra != rb : a.rows.size() != b.rows.size());
    if (!named) {
        by.clear(); ra.clear(); rb.clear();
        if (!shape) for (size_t r = 0; r < b.rows.size(); r++) { ra.push_back("Fila " + std::to_string(r + 1)); rb.push_back(ra.back()); }
    }
    int cells = 0, numbers = 0, rows = 0;
    for (size_t r = 0; r < rb.size(); r++) {
        const int i = indexOf(ra, rb[r]);
        if (i < 0) continue;
        rows++;
        for (size_t c = 0; c < cb.size(); c++) {
            const int j = columnOf(c);
            if (j < 0 || std::find(by.begin(), by.end(), c) != by.end()) continue;
            const std::string x = flat(a.cell(static_cast<size_t>(i), static_cast<size_t>(j))), y = flat(b.cell(r, c));
            if (x == y) continue;
            p.diffs.push_back(against(rb[r] + (cb[c].empty() ? "" : ", " + cb[c]), x, y));
            cells++; numbers += isNumber(x, y);
        }
    }
    const bool other = shape && !rows;                                                                      // no se reconoce ninguna fila: es otra tabla
    if (other) p.note = "Es otra tabla. Antes tenía " + std::to_string(a.rows.size()) + " filas y " + std::to_string(ca.size()) + " columnas; ahora, " +
                        std::to_string(b.rows.size()) + " y " + std::to_string(cb.size()) + ".";
    else if (shape) p.note = "Cambió de forma." + shapeNote(ra, rb, "fila", "filas") + shapeNote(ca, cb, "columna", "columnas");
    if (p.note.empty() && p.diffs.empty()) return;
    const char* what = numbers == cells ? "número" : "casilla";
    const std::string count = !cells ? "" : cells == 1 ? (numbers ? "un " : "una ") + std::string(what) : std::to_string(cells) + " " + what + "s";
    if (!other) p.brief = std::string(shape ? "la forma" : "") + (shape && cells ? " y " : "") + count + " de la tabla";
    out.parts.push_back(std::move(p));
}

// ---------------------------------------------------------------- qué cambió desde que se lo llevó: todo junto

TsChanges changesSince(const TsTaken& was, const TsItem& now) {
    TsChanges out; out.date = was.date;
    const TsTaken is = takenFrom(now); const bool question = now.kind == TsKind::Question;
    auto say = [&](const std::string& name, const std::string& brief, const std::string& x, const std::string& y) {
        if (x != y) textPart(out, name, brief, phrases(x), phrases(y));
    };
    say(question ? "La respuesta" : "La frase del comienzo", question ? "la respuesta" : "la frase del comienzo", was.answer, is.answer);
    if (was.figure != is.figure && was.figure != "?" && is.figure != "?")
        out.parts.push_back({"La figura", "la figura", was.figure.empty() ? WAS_NOT : is.figure.empty() ? IS_NOT : "Es otra imagen: la de ahora está abajo.", {}});
    say("El pie", "el pie", was.caption, is.caption);
    tablePart(out, was.table, is.table);
    if (!was.table.empty() && !is.table.empty()) say("La nota de la tabla", "la nota de la tabla", was.table.note, is.table.note);

    // Los textos se reconocen por su título; el que cambió sólo de título sigue siendo el mismo
    const size_t first = out.parts.size(); std::vector<int> from(is.blocks.size(), -1); std::vector<char> used(was.blocks.size());
    for (int pass = 0; pass < 2; pass++) for (size_t j = 0; j < is.blocks.size(); j++) for (size_t i = 0; i < was.blocks.size() && from[j] < 0; i++) {
        const TsBlock &x = was.blocks[i], &y = is.blocks[j];
        if (!used[i] && (pass ? phrases(x.text) == phrases(y.text) : x.title == y.title)) { from[j] = static_cast<int>(i); used[i] = 1; }
    }
    auto block = [&](const std::string& t, const std::string& x, const std::string& y) {
        say(t.empty() ? "El texto" : t, t.empty() ? "el texto" : "el texto «" + t + "»", x, y);
    };
    for (size_t j = 0; j < is.blocks.size(); j++) block(is.blocks[j].title, from[j] < 0 ? "" : was.blocks[from[j]].text, is.blocks[j].text);
    for (size_t i = 0; i < was.blocks.size(); i++) if (!used[i]) block(was.blocks[i].title, was.blocks[i].text, "");
    if (const size_t n = out.parts.size() - first; n > 1) for (size_t k = 0; k < n; k++) out.parts[first + k].brief = k ? "" : std::to_string(n) + " textos";

    std::vector<std::string> before, after;
    for (auto& s : was.yes) for (auto& q : phrases(s)) before.push_back(q);
    for (auto& s : is.yes) for (auto& q : phrases(s)) after.push_back(q);
    textPart(out, "Se puede escribir", "lo que se puede escribir", before, after);
    before = flatLines(was.latex); after = flatLines(is.latex);
    for (auto* v : {&before, &after}) v->erase(std::remove(v->begin(), v->end(), ""), v->end());
    textPart(out, "Las fórmulas", "las fórmulas", before, after);
    return out;
}

std::string TsChanges::summary() const {
    std::vector<std::string> v; std::string s;
    for (auto& p : parts) if (!p.brief.empty()) v.push_back(p.brief);
    for (size_t i = 0; i < v.size(); i++) s += (i == 0 ? "" : i + 1 == v.size() ? " y " : ", ") + v[i];
    return s;
}

// ---------------------------------------------------------------- buscar

std::string fold(const std::string& s) {
    // las letras con acento del bloque 0xC3 (À a ÿ), con su letra sin acento; lo demás queda igual
    static const char* plain = "aaaaaa.ceeeeiiii.nooooo..uuuuy..aaaaaa.ceeeeiiii.nooooo..uuuuy.y";
    std::string out;
    for (size_t i = 0; i < s.size(); i++) {
        const unsigned char c = static_cast<unsigned char>(s[i]), next = i + 1 < s.size() ? static_cast<unsigned char>(s[i + 1]) : 0;
        if (c == 0xC2 && next == 0xA0) { out += ' '; i++; }                                  // el espacio que no se corta, entre un número y su unidad
        else if (c == 0xC3 && next >= 0x80 && next < 0xC0 && plain[next - 0x80] != '.') { out += plain[next - 0x80]; i++; }
        else out += c < 0x80 ? static_cast<char>(std::tolower(c)) : static_cast<char>(c);
    }
    return out;
}
std::vector<std::string> splitWords(const std::string& s) {
    std::vector<std::string> v; std::string w;
    for (char c : s + " ") { if (c == ' ' || c == '\t' || c == '\n') { if (!w.empty()) v.push_back(w); w.clear(); } else w += c; }
    return v;
}
// Cuánto vale una palabra en un texto: 0 no está, 1 está en medio de otra, 2 empieza una palabra, 3 empieza el texto
static int wordScore(const std::string& t, const std::string& w) {
    int best = 0;
    for (size_t p = t.find(w); p != std::string::npos; p = t.find(w, p + 1)) {
        if (p == 0) return 3;
        const unsigned char before = static_cast<unsigned char>(t[p - 1]);
        best = std::max(best, std::isalnum(before) || before >= 0x80 ? 1 : 2);
    }
    return best;
}
int matchScore(const std::string& name, const std::string& body, const std::vector<std::string>& words) {
    int total = 0;
    for (auto& w : words) {
        const int n = wordScore(name, w), b = wordScore(body, w);
        if (!n && !b) return 0;                        // tienen que estar todas
        total += n ? 10 + 5 * n : b;
    }
    return total;
}

std::string longDate(const std::string& iso) {
    static const char* months[] = {"enero", "febrero", "marzo", "abril", "mayo", "junio", "julio", "agosto", "septiembre", "octubre", "noviembre", "diciembre"};
    int y = 0, m = 0, d = 0, hh = 0, mm = 0;
    const int n = std::sscanf(iso.c_str(), "%d-%d-%d%*[ T]%d:%d", &y, &m, &d, &hh, &mm);
    if (n < 3 || m < 1 || m > 12) return iso;
    char b[64];
    if (n >= 5) std::snprintf(b, sizeof b, "%d de %s, %02d:%02d", d, months[m - 1], hh, mm);
    else std::snprintf(b, sizeof b, "%d de %s", d, months[m - 1]);
    return b;
}

// ---------------------------------------------------------------- abrir con el programa de siempre

std::string programFor(const std::string& mime) {
    std::string name;
    if (NO_EXTERNAL) return name;
    runProcess({"timeout", "2", "xdg-mime", "query", "default", mime}, [&](const std::string& line) {        // también llegan sus errores: sólo vale un .desktop
        if (name.empty() && endsWith(line, line.size(), ".desktop")) name = line;
    });
    return name;
}
// construye.py anota en .evoviz.json lo que entregó: de «X», «X (nuevo)», «X (nuevo 2)»… vale el último anotado. Los otros son los que cambió el autor
std::string newestCopy(const std::string& dir, const std::string& rel) {
    const fs::path base(dir), p(rel); std::string text, newest = rel; std::error_code ec;
    if (!readText((base / ".evoviz.json").string(), text)) return rel;
    const Json given = Json::parse(text);
    for (int n = 1; n < 100; n++) {
        const std::string mark = n > 1 ? " (nuevo " + std::to_string(n) + ")" : " (nuevo)";
        const std::string copy = (p.parent_path() / (p.stem().string() + mark + p.extension().string())).string();
        if (given.has(copy.c_str()) && fs::exists(base / copy, ec)) newest = copy;
    }
    return newest;
}
bool openExternal(const std::string& target, std::string& err) {
    std::error_code ec;
    const bool web = target.rfind("http://", 0) == 0 || target.rfind("https://", 0) == 0;
    if (!web && !fs::exists(target, ec)) { err = "Todavía no existe " + target; return false; }
    if (NO_EXTERNAL) return true;
    const std::string what = web ? target : fs::absolute(target, ec).string();
    char* argv[] = {const_cast<char*>("xdg-open"), const_cast<char*>(what.c_str()), nullptr};

    // sin nuestra entrada ni salida y en su propia sesión: sigue abierto aunque se cierre evoviz
    posix_spawn_file_actions_t files; posix_spawn_file_actions_init(&files);
    for (int fd = 0; fd < 3; fd++) posix_spawn_file_actions_addopen(&files, fd, "/dev/null", fd ? O_WRONLY : O_RDONLY, 0);
    posix_spawnattr_t attr; posix_spawnattr_init(&attr); posix_spawnattr_setflags(&attr, POSIX_SPAWN_SETSID);
    pid_t pid = 0;
    const int r = posix_spawnp(&pid, argv[0], &files, &attr, argv, environ);
    posix_spawn_file_actions_destroy(&files); posix_spawnattr_destroy(&attr);
    if (r != 0) { err = std::string("No se pudo ejecutar xdg-open: ") + std::strerror(r); return false; }
    std::thread([pid]() { int st = 0; waitpid(pid, &st, 0); }).detach();      // recoger el proceso cuando termine
    return true;
}

} // namespace evoviz
