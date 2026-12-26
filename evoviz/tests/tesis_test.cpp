// evoviz_tesis: prueba sin pantalla de la pestaña «Tesis»: leer tesis.json aunque venga incompleto, no perder nunca las notas del autor, decirle qué cambió
// en lo que ya se llevó, buscar sin acentos, pasar las tablas a texto y poner los nombres de hoy a los archivos de antes.
// Trabaja en la carpeta que se le da, que no debe ser la de la tesis:   evoviz_tesis <carpeta vacía>
#include "campaign.hpp"
#include "nombres.hpp"
#include "operadores.hpp"
#include "tesis.hpp"
#include <atomic>
#include <chrono>
#include <cstdio>
#include <filesystem>
#include <fstream>
#include <iterator>
#include <thread>

namespace fs = std::filesystem;
using namespace evoviz;

static int bad = 0;
static void check(bool ok, const char* what) { std::printf("%s  %s\n", ok ? "bien" : "MAL ", what); bad += !ok; }
static void put(const std::string& path, const std::string& s) { std::ofstream(path, std::ios::binary) << s; }
static std::string get(const std::string& path) { std::ifstream f(path, std::ios::binary); return {std::istreambuf_iterator<char>(f), std::istreambuf_iterator<char>()}; }

static void testLoad(const std::string& dir) {
    const std::string file = dir + "/tesis.json"; Tesis t; std::string err;
    fs::remove(file);
    check(!t.load(file, err) && err.find("No existe") == 0, "tesis.json que no existe: lo dice");
    put(file, "");
    check(!t.load(file, err) && err.find("vacío") != std::string::npos, "vacío: lo dice");
    put(file, "[1, 2]");
    check(!t.load(file, err), "que no es un objeto: lo dice");
    put(file, "{}");
    check(!t.load(file, err) && !err.empty(), "sin capítulos ni elementos: lo dice");

    const std::string good = u8R"({"titulo":"T","capitulos":[{"id":"a","nombre":"Uno"}],"elementos":[{"id":"x","capitulo":"a","tipo":"figura","figura":{"ancho":1890,"alto":900},"numeros":[{"nombre":"n","n":50}]},
        {"id":"x"},{"titulo":"sin id"},{"id":"solo"},{"id":"y","capitulo":"a","tabla":{"columnas":["A","B"],"alinea":"lr","filas":[["a & b","1 | 2","de más"],["c"]]},"ver":{"tipo":"casilla","camino":"2","fase":0}}],"otro":{"α":1}})";
    put(file, good);
    check(t.load(file, err) && t.items.size() == 3 && t.chapters.size() == 2, "campos ausentes, id repetido y sin id: se lee lo que se puede");
    const TsItem* x = t.find("x"); const TsItem* y = t.find("y"); const TsItem* solo = t.find("solo");
    check(x && x->has_fig && x->fig_w == 1890 && x->numbers.size() == 1 && x->numbers[0].n == "50", "figura y números (un número vale como texto)");
    check(solo && solo->title == "solo" && t.chapter(solo->chapter), "un elemento sin nada tiene título y capítulo");
    check(solo && solo->state == TsState::Draft, "sin estado no se da por listo");
    check(y && y->link.kind == TsLink::Cell && y->link.path == 2 && y->link.phase == 0, "enlace a una casilla");
    check(y && y->table.width() == 3 && y->table.cell(1, 2).empty(), "tabla con filas de distinto largo");
    check(y && y->table.tsv() == "A\tB\t\na & b\t1 | 2\tde más\nc\t\t\n", "tabla para Excel");
    check(y && y->table.asLatex().find("a \\& b & 1 | 2 & de más \\\\") != std::string::npos, "tabla para LaTeX, con los signos escapados");
    check(y && y->table.asMarkdown().find("| a & b | 1 \\| 2 | de más |") != std::string::npos, "tabla para Markdown");
    check(t.signs.find(u8"α") != std::string::npos, "signos poco comunes para el atlas");

    put(file, u8R"J({"capitulos":[{"id":"a","previstos":["x","z"]}],"elementos":[{"id":"x","capitulo":"a","latex":"e = mc^2","tabla":{"columnas":["A"],"filas":[["1"],["2"]],"destaca":[1]},
        "numeros":[{"nombre":"n","valor":"","llega":"el 28"}]}],"referencias":[{"clave":"k","corta":"Stanley (2002)","texto":"t"}]})J");
    check(t.load(file, err) && t.chapters.size() == 1 && t.chapters[0].planned.size() == 2 && t.find("x")->latex == "e = mc^2", "ids previstos y fórmulas");
    check(t.find("x")->table.bold.count(1) == 1 && t.find("x")->numbers[0].due == "el 28" && t.refs[0].brief == "Stanley (2002)" && t.refs[0].text == "t", "filas destacadas, números que faltan y referencias");
    put(file, u8R"({"elementos":[{"id":"x","titulo":"  \n","respuesta":"\n\n- hola \n\n","bloques":[{"texto":"\n "},{"texto":"\n- uno\n- dos\n"}]}]})");
    check(t.load(file, err) && t.find("x")->title == "x" && t.find("x")->answer == "- hola" && t.find("x")->blocks.size() == 1 && t.find("x")->blocks[0].text == "- uno\n- dos",
          "las líneas vacías del comienzo y los espacios del final no cuentan");
    put(file, good); t.load(file, err);
    check(t.page == "todo.html" && t.word.empty() && t.overleaf.empty() && t.chapters[0].word.empty(), "sin «archivos»: la página de siempre y ningún documento");
    put(file, u8R"({"archivos":{"word":"word/Tesis completa.docx","overleaf":"tesis_overleaf.zip"},"capitulos":[{"id":"a","archivos":{"word":"word/Capítulo 6.docx"}},{"id":"b"}]})");
    check(t.load(file, err) && t.page.empty() && t.word == "word/Tesis completa.docx" && t.overleaf == "tesis_overleaf.zip" && t.chapters[0].word == u8"word/Capítulo 6.docx" && t.chapters[1].word.empty(),
          "los documentos de la tesis y de cada capítulo; el que falta queda vacío");
    put(file, good); t.load(file, err);

    const std::string before = t.title; t.title = "la de antes";
    put(file, good.substr(0, good.size() / 2));
    check(!t.load(file, err) && t.title == "la de antes" && t.items.size() == 3, "a medio escribir: avisa y conserva lo anterior");
}

static void testNotes(const std::string& dir) {
    const std::string file = dir + "/mis_notas.json"; std::string err, notice;
    fs::remove(file);
    Notes n;
    check(n.open(file, err) && n.at("x").progress == 0 && !n.dirty(), "sin archivo: libreta en blanco");
    n.setProgress("x", 1); n.setText("x", "\nuna nota\ncon \"comillas\" y acentos: ñandú \n\n");
    check(n.dirty() && n.save(notice) && !n.dirty() && notice.empty() && !fs::exists(file + ".tmp"), "se guarda y no deja el temporal");
    Notes again;
    check(again.open(file, err) && again.at("x").progress == 1 && again.at("x").text == n.at("x").text && !again.at("x").date.empty(), "al volver a abrir está igual");

    // otro programa (u otra ventana de evoviz) agrega una nota y un campo que no conocemos
    put(file, u8R"({"version":1,"extra":"no tocar","elementos":{"x":{"avance":"borrador","nota":"vieja","color":"rojo"},"viejo":{"avance":"escrito","nota":"de un id que ya no existe"}}})");
    n.setText("x", "la mía");
    check(n.save(notice) && !notice.empty(), "guardar con el archivo cambiado por fuera");
    const Json j = Json::parse(get(file));
    check(j["extra"].str() == "no tocar" && j["elementos"]["viejo"]["nota"].str() == "de un id que ya no existe" && n.at("viejo").progress == 2, "se conserva lo que escribió el otro");
    check(j["elementos"]["x"]["nota"].str() == "vieja\n\nla mía" && n.at("x").text == "vieja\n\nla mía" && j["elementos"]["x"]["color"].str() == "rojo", "si los dos escribieron en la misma nota, quedan los dos textos");
    n.setText("x", "la mía"); check(n.save(notice) && notice.empty() && Json::parse(get(file))["elementos"]["x"]["nota"].str() == "la mía", "y después manda lo que se escriba");

    put(file, "se daña con la app abierta"); n.setText("y", "otra");
    check(n.save(notice) && !notice.empty() && Json::parse(get(file))["elementos"]["x"]["nota"].str() == "la mía" && n.at("viejo").progress == 2 && n.at("y").text == "otra",
          "si se daña con la app abierta, se vuelve a escribir todo lo que había leído");
    const std::string when = n.at("x").date; fs::remove(file);
    check(!n.poll() && n.dirty() && n.at("viejo").progress == 2, "si desaparece con la app abierta, no se olvida nada");
    check(n.save(notice) && notice.empty() && !n.dirty() && Json::parse(get(file))["elementos"]["x"]["nota"].str() == "la mía" && n.at("x").date == when, "y se vuelve a escribir entero");
    fs::remove(file); n.setText("y", "otra más");
    check(n.save(notice) && Json::parse(get(file))["elementos"]["x"]["nota"].str() == "la mía" && n.at("y").text == "otra más", "también si desaparece justo antes de guardar");

    put(file, "{\"elementos\": {\"x\"");
    Notes broken;
    check(!broken.open(file, err) && !err.empty(), "ilegible: lo dice al abrir");
    broken.setText("z", "nueva");
    check(broken.save(notice) && !notice.empty(), "y al guardar aparta una copia");
    int copies = 0;
    for (auto& e : fs::directory_iterator(dir)) if (e.path().filename().string().rfind("mis_notas_ilegible_", 0) == 0 && get(e.path().string()) == "{\"elementos\": {\"x\"") copies++;
    check(copies == 1 && Json::parse(get(file))["elementos"]["z"]["nota"].str() == "nueva", "la copia tiene lo que había");

    Notes nowhere;
    nowhere.open("/proc/no_se_puede/mis_notas.json", err); nowhere.setText("x", "a");
    check(!nowhere.save(notice) && nowhere.dirty() && !notice.empty(), "si no se puede escribir, avisa y queda pendiente");
}

// Lo que el autor se llevó y qué cambió desde entonces
static std::string plain(const TsPhrase& p) { std::string s; for (auto& q : p) s += (s.empty() ? "" : " ") + (q.changed ? "[" + q.text + "]" : q.text); return s; }      // [lo que cambió]
static std::string all(const TsChanges& c) {
    std::string s;
    for (auto& p : c.parts) { s += p.name + ": " + p.note + "\n"; for (auto& d : p.diffs) s += d.name + "|" + plain(d.before) + "|" + plain(d.now) + "\n"; }
    return s;
}
static void testChanges(const std::string& dir) {
    const std::string json = dir + "/tesis.json", base = u8R"J("tipo":"figura","numero":"6.1","estado":"en_curso","actualizado":"2026-12-26 10:00","relacionados":["y"],"figura":{"ancho":10,"alto":5,"huella":"a1"},
        "respuesta":"En dos robots, sí. Falta Walker2d.","pie":"Las 10 peores mezclas. Hopper va de 10.0 a 13.4 m. El intervalo es de 95 %.","si":["Protege en dos robots."],
        "bloques":[{"titulo":"Qué muestra","texto":"Hopper da 13.3 m. Walker2d no está."},{"titulo":"Cómo se hizo","texto":"- Con 50 corridas.\n- Semillas nuevas."}],
        "tabla":{"columnas":["Método","Hopper (m)","Walker2d (m)"],"alinea":"lrr","filas":[["Repartir parejo","13.4","11.7"],["AOS con estado","13.3 [12.1, 14.4]","pendiente"]],"nota":"En metros."})J";
    using Swaps = std::vector<std::pair<std::string, std::string>>;
    auto item = [&](const Swaps& swaps) {                                       // el mismo elemento con estos cambios
        std::string s = base, err; Tesis t;
        for (auto& q : swaps) { const size_t k = s.find(q.first); if (k == std::string::npos) check(false, ("la prueba busca «" + q.first + "»").c_str()); else s.replace(k, q.first.size(), q.second); }
        put(json, "{\"elementos\":[{\"id\":\"x\"," + s + "}]}");
        return t.load(json, err) ? t.items[0] : TsItem();
    };
    const TsTaken was = takenFrom(item({}));
    auto now = [&](const Swaps& swaps) { return changesSince(was, item(swaps)); };
    const std::string table = base.substr(base.find("\"tabla\""));

    check(was.figure == "a1" && now({}).parts.empty(), "igual que cuando se lo llevó: no hay nada que avisar");
    check(now({{"6.1", "7.3"}, {"en_curso", "listo"}, {"12-26 10:00", "12-27 09:00"}, {"[\"y\"]", "[]"}, {"\"ancho\":10", "\"ancho\":20"}}).parts.empty(), "la fecha, el número de figura, el estado y los enlaces no son un cambio");
    check(now({{"peores mezclas. ", "peores\u00a0mezclas.\\n"}, {"Semillas nuevas.", "Semillas  nuevas. "}}).parts.empty(), "un espacio o un salto de línea tampoco");

    TsChanges c = now({{"a1", "b2"}, {"13.4 m", "13.5 m"}, {"pendiente", "12.3 [11.0, 13.5]"}, {"\"13.4\"", "\"13.5\""}});
    check(c.summary() == "la figura, el pie y 2 números de la tabla", "el aviso dice qué cambió");
    check(all(c).find("|Hopper va de 10.0 a [13.4] m.|Hopper va de 10.0 a [13.5] m.\n") != std::string::npos && all(c).find("Las 10 peores") == std::string::npos, "del pie, sólo la frase que cambió y con la palabra marcada");
    check(all(c).find("Repartir parejo, Hopper (m)|13.4|13.5\nAOS con estado, Walker2d (m)|pendiente|12.3 [11.0, 13.5]\n") != std::string::npos, "de la tabla, cada casilla con el nombre de su fila y de su columna");
    c = now({{"13.3 [12.1, 14.4]", "13.3 [12.0, 14.4]"}});
    check(c.summary() == "un número de la tabla" && all(c).find("|13.3 [[12.1,] 14.4]|13.3 [[12.0,] 14.4]") != std::string::npos, "dentro de una casilla, lo que cambió");
    check(now({{"pendiente", "no se corrió"}}).summary() == "una casilla de la tabla", "si no hay cifras no se le llama número");
    check(now({{"pendiente", "Falta, llega el 27 de diciembre"}}).summary() == "una casilla de la tabla", "ni si es un texto que trae alguna");
    c = changesSince(takenFrom(item({{"El intervalo es de 95 %.", "Son 37\u00a0551 corridas."}})), item({{"El intervalo es de 95 %.", "Son 37\u00a0861 corridas."}}));
    check(all(c).find("|Son [37 551] corridas.|Son [37 861] corridas.") != std::string::npos, "un número con los miles aparte se marca entero");

    c = now({{"Falta Walker2d.", "En Walker2d no."}, {"Hopper da 13.3 m. ", ""}, {"- Semillas nuevas.", "- Semillas nuevas.\\n- Se repitió."}});
    check(c.summary() == "la frase del comienzo y 2 textos", "varios textos se cuentan");
    check(all(c).find(u8"Qué muestra: \n|Hopper da 13.3 m.|\n") != std::string::npos && all(c).find(u8"Cómo se hizo: \n||Se repitió.\n") != std::string::npos, "una frase que ya no está y una nueva se dicen como tales");
    check(now({{"Protege en dos", "Protege en los tres"}}).summary() == "lo que se puede escribir", "lo que se puede escribir");
    c = now({{"Hopper da 13.3 m. Walker2d no está.", "Walker2d no está. Hopper da 13.3 m."}});
    check(c.summary() == u8"el texto «Qué muestra»" && c.parts[0].diffs.empty() && !c.parts[0].note.empty(), "las mismas frases en otro orden: se dice, sin inventar frases nuevas");
    check(now({{"Qué muestra", "Qué se ve"}}).parts.empty() && now({{"Cómo se hizo", "Método"}, {"50 corridas", "60 corridas"}}).summary() == "2 textos", "un texto que cambió sólo de título sigue siendo el mismo");
    check(all(now({{"En dos robots, sí. Falta Walker2d.", "Todavía nada."}})).find("|En dos robots, sí.|\n") != std::string::npos, "una frase que no se parece a ninguna no se empareja");
    const TsTaken dots = takenFrom(item({{"Con 50 corridas.", "J. Pérez midió 3.5 m. Hopper dio más. ¿Y Ant? No (ver 2.1). 3 robots."}}));
    c = changesSince(dots, item({{"Con 50 corridas.", "J. Pérez midió 3.6 m. Hopper dio más. ¿Y Ant? No (ver 2.1). 3 robots."}}));
    check(c.parts.size() == 1 && all(c).find("|J. Pérez midió [3.5] m.|J. Pérez midió [3.6] m.\n") != std::string::npos, "las frases se cortan en el punto, no en una inicial ni en un decimal");

    // la forma de la tabla
    c = now({{"[\"Repartir parejo\",\"13.4\",\"11.7\"]", "[\"Repartir parejo\",\"13.4\",\"11.9\"],[\"Mezcla de Optuna\",\"13.5\",\"11.7\"]"}});
    check(c.summary() == "la forma y un número de la tabla" && c.parts[0].note.find(u8"Hay una fila nueva: «Mezcla de Optuna»") != std::string::npos && c.parts[0].diffs.size() == 1 && c.parts[0].diffs[0].name == "Repartir parejo, Walker2d (m)",
          "una fila nueva se dice, y las demás se siguen comparando por su nombre");
    c = now({{"\"Hopper (m)\",", ""}, {"\"13.4\",", ""}, {"\"13.3 [12.1, 14.4]\",", ""}});
    check(c.summary() == "la forma de la tabla" && c.parts[0].note.find(u8"Ya no está la columna «Hopper (m)»") != std::string::npos && c.parts[0].diffs.empty(), "una columna que ya no está");
    c = now({{"Repartir parejo", "Pesos"}, {"AOS con estado", "Optuna"}});
    check(c.summary() == "la tabla" && c.parts[0].diffs.empty() && c.parts[0].note.find("Es otra tabla") == 0, "si ninguna fila es la misma no se inventa un emparejamiento");
    c = now({{"[\"Repartir parejo\",\"13.4\",\"11.7\"],", ""}, {"\"pendiente\"]", "\"pendiente\"],[\"Repartir parejo\",\"13.4\",\"11.7\"]"}});
    check(c.summary() == "la forma de la tabla" && c.parts[0].diffs.empty() && c.parts[0].note.find("otro orden") != std::string::npos, "las mismas filas en otro orden");
    const TsItem twice = item({{"Repartir parejo", "AOS con estado"}});
    c = changesSince(takenFrom(twice), item({{"Repartir parejo", "AOS con estado"}, {"11.7", "11.8"}}));
    check(c.parts.size() == 1 && c.parts[0].diffs.size() == 1 && c.parts[0].diffs[0].name == "Fila 1, Walker2d (m)", "filas que se llaman igual: se cuentan por su lugar");
    c = changesSince(takenFrom(twice), item({{"[\"Repartir parejo\",\"13.4\",\"11.7\"]", "[\"AOS con estado\",\"13.4\",\"11.7\"],[\"AOS con estado\",\"1\",\"2\"]"}}));
    check(c.parts.size() == 1 && c.parts[0].diffs.empty() && c.parts[0].note.find("Antes tenía 2 filas y 3 columnas; ahora, 3 y 3") != std::string::npos, "y si además cambia la forma, sólo se dice eso");
    const std::string groups = u8R"J("tabla":{"columnas":["Robot","","Hopper (m): AP","Optuna","Walker2d (m): AP","Optuna"],"alinea":"llrrrr","filas":[["Con 20","Mala","1","2","3","4"],["","Afinada","5","6","7","8"],["Con 150","Mala","1","2","3","4"],["","Afinada","5","6","7","9"]]})J";
    c = changesSince(takenFrom(item({{table, groups}})), item({{table, groups}, {"\"9\"", "\"10\""}}));
    check(c.parts.size() == 1 && all(c).find("Con 150, Afinada, Walker2d (m), Optuna|9|10") != std::string::npos, "filas y columnas agrupadas: el nombre entero");

    // lo que antes no estaba, y lo que ya no está
    const TsItem bare = item({{",\n        " + table, ""}, {"\"figura\":{\"ancho\":10,\"alto\":5,\"huella\":\"a1\"},", ""}});
    check(bare.table.empty() && !bare.has_fig && changesSince(takenFrom(bare), item({})).summary() == "la figura y la tabla" && changesSince(takenFrom(bare), item({})).parts[1].note == "Cuando te lo llevaste no estaba.", "no tenía figura ni tabla y ahora sí");
    check(changesSince(was, bare).summary() == "la figura y la tabla" && changesSince(was, bare).parts[1].note == "Ya no está.", "y al revés");
    check(changesSince(takenFrom(item({{",\"huella\":\"a1\"", ""}})), item({})).parts.empty(), "si no se sabe qué figura era, no se acusa un cambio");
    const TsItem formula = item({{"\"pie\"", "\"latex\":\"a = 1\\n\\nb = 2\",\"pie\""}});
    check(changesSince(takenFrom(formula), item({{"\"pie\"", "\"latex\":\"a = 1\\nb = 3\",\"pie\""}})).summary() == "las fórmulas", "las fórmulas, línea por línea");
    fs::remove(json);
}

static void testUses(const std::string& dir) {
    const std::string file = dir + "/mis_usos.json"; std::string err, notice;
    fs::remove(file);
    auto item = [](const std::string& id, const std::string& caption) {
        TsItem e; e.id = id; e.title = id; e.caption = caption; e.has_fig = true; e.fig_print = "a1"; e.answer = "Sí."; e.latex = "a = 1"; e.yes = {"Una frase."}; e.blocks = {{"Qué muestra", "- uno\n- dos"}, {"", "Otro."}};
        e.table.columns = {"A", "B"}; e.table.rows = {{"x", "1"}, {"y"}}; e.table.note = "Nota.";
        return e;
    };
    auto news = [](const Uses& u, const TsItem& it) { const TsTaken* t = u.at(it.id); return t ? changesSince(*t, it).summary() : std::string("no está anotado"); };
    const TsItem x = item("x", "El pie."), x2 = item("x", "El pie, corregido."), y = item("y", "Otro pie.");

    Uses u;
    check(u.open(file, err) && !u.at("x") && !u.dirty() && u.save(notice) && !fs::exists(file), "sin archivo: no se ha llevado nada, y no se crea uno vacío");
    check(u.take(x) && u.dirty() && u.save(notice) && !u.dirty() && notice.empty() && !fs::exists(file + ".tmp"), "llevarse algo lo anota y se guarda sin dejar el temporal");
    Uses again;
    check(again.open(file, err) && again.at("x") && news(again, x).empty() && !again.at("x")->date.empty() && again.at("x")->blocks.size() == 2 && again.at("x")->table.rows.size() == 2, "al volver a abrir está igual, y no acusa ningún cambio");
    check(news(u, x2) == "el pie" && !u.take(x2) && !u.dirty() && news(u, x2) == "el pie", "si cambió, volver a llevárselo no borra el aviso");
    check(news(u, x).empty(), "si el elemento vuelve a ser como antes, deja de avisar");
    const TsTaken was = *u.at("x"); u.renew(x2);
    check(news(u, x2).empty() && u.save(notice) && again.poll() && news(again, x2).empty(), "«Ya lo puse al día» lo anota como está hoy");
    u.put("x", was);
    check(news(u, x2) == "el pie" && u.save(notice) && again.poll() && news(again, x2) == "el pie" && again.at("x")->date == was.date, "y «Deshacer» lo devuelve, también en el archivo");
    u.forget("x");
    check(!u.at("x") && u.save(notice) && !Json::parse(get(file))["elementos"].has("x") && u.take(x) && u.save(notice) && news(u, x).empty(), "al volver a «Sin usar» se borra, y se puede anotar de nuevo");
    u.forget("x"); u.take(x2);
    check(u.save(notice) && Json::parse(get(file))["elementos"]["x"]["pie"].str() == "El pie, corregido.", "borrar y anotar antes de guardar: vale lo nuevo");

    // dos ventanas de evoviz abiertas a la vez, y un campo que no conocemos
    Json j = Json::parse(get(file)); Json e = j["elementos"]["x"]; e.set("color", "rojo"); Json all = j["elementos"]; all.set("x", e); Json gone = Json::object(); gone.set("fecha", "2026-12-20").set("pie", "de un id que ya no existe");
    all.set("viejo", gone); j.set("elementos", all).set("extra", "no tocar"); put(file, j.dump(2));
    Uses a, b; a.open(file, err); b.open(file, err);
    a.take(y); a.renew(x); a.save(notice);
    b.take(item("y", "Otro pie, más nuevo.")); b.save(notice);
    check(b.at("y")->caption == "Otro pie." && news(b, x).empty(), "dos ventanas: queda lo primero que se llevó, y cada una ve lo que guardó la otra");
    j = Json::parse(get(file));
    check(j["extra"].str() == "no tocar" && j["elementos"]["x"]["color"].str() == "rojo" && j["elementos"]["x"]["pie"].str() == "El pie." && j["elementos"]["viejo"]["pie"].str() == "de un id que ya no existe" && b.at("viejo"),
          "se conserva lo que no conocemos y el elemento que ya no existe");
    b.forget("y"); a.poll(); check(b.save(notice) && a.at("y") && a.poll() && !a.at("y"), "lo que borra una ventana se borra en la otra");

    a.forget("x"); put(file, "se daña con la app abierta");
    check(a.save(notice) && !notice.empty() && a.at("viejo") && Json::parse(get(file))["elementos"].has("viejo") && !a.at("x"), "si se daña con la app abierta, se vuelve a escribir todo lo que había leído");
    fs::remove(file);
    check(!a.poll() && a.dirty() && a.save(notice) && notice.empty() && Json::parse(get(file))["elementos"].has("viejo") && a.at("viejo"), "si desaparece, también");

    put(file, "{\"elementos\": {\"x\"");
    Uses broken;
    check(!broken.open(file, err) && !err.empty() && broken.take(y) && broken.save(notice) && !notice.empty(), "ilegible: lo dice, y al guardar aparta una copia");
    int copies = 0;
    for (auto& f : fs::directory_iterator(dir)) if (f.path().filename().string().rfind("mis_usos_ilegible_", 0) == 0 && get(f.path().string()) == "{\"elementos\": {\"x\"") copies++;
    check(copies == 1 && Json::parse(get(file))["elementos"]["y"]["pie"].str() == "Otro pie.", "la copia tiene lo que había");
    Uses nowhere;
    nowhere.open("/proc/no_se_puede/mis_usos.json", err); nowhere.take(x);
    check(!nowhere.save(notice) && nowhere.dirty() && nowhere.at("x"), "si no se puede escribir, avisa y queda pendiente");

    // la tesis entera, con todo cambiado: se compara una vez al cargar, y tiene que tomar menos que un cuadro
    Uses whole; whole.open(file, err); std::vector<TsItem> items, later; std::string text;
    for (int k = 0; k < 40; k++) text += "En Hopper la mezcla número " + std::to_string(k) + " llega a 13." + std::to_string(k) + " m con 50 corridas. ";
    for (int k = 0; k < 117; k++) {
        TsItem q = item("e" + std::to_string(k), text); q.table.rows.clear();
        for (int r = 0; r < 12; r++) q.table.rows.push_back({"fila " + std::to_string(r), std::to_string(r + k)});
        items.push_back(q); q.caption += "Una más."; q.table.rows[3][1] = "-1"; later.push_back(q);
    }
    for (auto& q : items) whole.take(q);
    const auto t0 = std::chrono::steady_clock::now();
    const bool saved = whole.save(notice);
    const auto t1 = std::chrono::steady_clock::now();
    int changed = 0; for (auto& q : later) changed += news(whole, q) == "el pie y un número de la tabla";
    const auto t2 = std::chrono::steady_clock::now(); const auto ms = [](auto p, auto q) { return std::chrono::duration<double, std::milli>(q - p).count(); };
    std::printf("      117 elementos: guardarlos, %.0f ms; compararlos con todos cambiados, %.0f ms\n", ms(t0, t1), ms(t1, t2));
    check(saved && changed == 117 && ms(t1, t2) < 1000, "la tesis entera se compara de una vez");
}

// Dos ventanas que guardan en el mismo instante, muchas veces: cada una lee, cambia lo suyo y escribe, y ninguna pisa a la otra
static void testTwoWindows(const std::string& dir) {
    const std::string uses = dir + "/usos_dos.json", notes = dir + "/notas_dos.json"; const int each = 25; std::atomic<int> failed{0};
    fs::remove(uses); fs::remove(notes);
    auto window = [&](const std::string& who) {
        Uses u; Notes n; std::string err, notice; u.open(uses, err); n.open(notes, err);
        for (int k = 0; k < each; k++) {
            TsItem it; it.id = who + std::to_string(k); it.caption = "El pie de " + it.id;
            u.take(it); n.setText(it.id, it.caption); failed += !u.save(notice) + !n.save(notice);
        }
    };
    std::thread one(window, "a"), two(window, "b"); one.join(); two.join();
    for (const std::string& f : {uses, notes}) {
        const Json all = Json::parse(get(f))["elementos"];
        check(!failed && all.o.size() == 2 * each && !fs::exists(f + ".tmp"), f == uses ? "dos ventanas anotan a la vez: no se pisan" : "ni las notas");
    }

    // la misma nota abierta en las dos
    fs::remove(notes); Notes a, b; std::string err, notice; a.open(notes, err); b.open(notes, err);
    a.setText("x", "Uno."); a.save(notice); b.setProgress("x", 1);
    check(b.save(notice) && notice.empty() && b.at("x").text == "Uno." && a.poll() && a.at("x").progress == 1 && a.at("x").text == "Uno.", "una escribe y la otra marca el avance: quedan las dos cosas");
    b.setText("x", "Uno. Dos."); b.save(notice); a.setText("x", "Uno. Tres.");
    check(!a.poll() && a.save(notice) && !notice.empty() && a.at("x").text == "Uno. Dos.\n\nUno. Tres." && b.poll() && b.at("x").text == a.at("x").text, "las dos escriben: quedan los dos textos, y lo dice");
    b.setText("x", ""); b.save(notice); a.poll(); check(notice.empty() && a.at("x").text.empty(), "borrar una nota también se ve en la otra");
}

// El autor escribió en un documento de informe_tesis: construye.py dejó lo nuevo al lado y lo anotó en .evoviz.json, que es lo que hay que abrir
static void testNewestCopy(const std::string& dir) {
    const std::string rel = "word/Capítulo 6.docx", second = "word/Capítulo 6 (nuevo).docx", third = "word/Capítulo 6 (nuevo 2).docx", list = dir + "/.evoviz.json";
    auto given = [&](const std::string& which) { put(list, "{\"" + which + "\": [\"ab12\"], \"word/Otro.docx\": [\"cd34\"]}"); };
    fs::create_directories(dir + "/word"); fs::remove(list); put(dir + "/" + rel, "a");
    check(newestCopy(dir, rel) == rel, "sin lista de lo entregado, el documento de siempre");
    given(rel); check(newestCopy(dir, rel) == rel, "nadie escribió en él: el de siempre");
    put(dir + "/" + second, "b"); given(second); check(newestCopy(dir, rel) == second, "el autor escribió en él: el (nuevo)");
    put(dir + "/" + third, "c"); given(third); check(newestCopy(dir, rel) == third, "y también en el (nuevo): el (nuevo 2)");
    fs::remove(dir + "/" + second); check(newestCopy(dir, rel) == third, "borró el (nuevo), que ya no le servía: sigue siendo el (nuevo 2)");
    fs::remove(dir + "/" + third); check(newestCopy(dir, rel) == rel, "borró también ése: el que queda");
    put(dir + "/" + second, "b"); given(rel);
    check(newestCopy(dir, rel) == rel, "borró el suyo y siguió escribiendo en el (nuevo): el de siempre, que se rehízo");
    put(list, "{\"word"); check(newestCopy(dir, rel) == rel, "si la lista no se entiende, el de siempre");
}

static void testText() {
    check(fold(u8"Árbol ÑANDÚ Q-learning") == "arbol nandu q-learning", "sin acentos y en minúsculas");
    check(fold(u8"5\u00a0m") == "5 m", "el espacio que no se corta vale como espacio");
    check(matchScore("agregar neurona", "parte una conexion", splitWords("neur parte")) > 0, "tienen que estar todas las palabras");
    check(matchScore("agregar neurona", "parte una conexion", splitWords("neur peso")) == 0, "si falta una, no calza");
    check(matchScore("neurona", "", {"neu"}) > matchScore("agregar neurona", "", {"neu"}), "primero lo que empieza igual");
    check(longDate("2026-12-25 22:40") == "25 de diciembre, 22:40" && longDate("2026-01-03") == "3 de enero" && longDate("ayer") == "ayer", "fechas en palabras");
}

// Los archivos de noviembre y diciembre se leen con los nombres y los colores de hoy (nombres.hpp, operadores.hpp)
static void testNames() {
    check(asInThesis("AOS con estado, desde la uniforme") == "AOS con estado (versión anterior), desde la uniforme", "el modelo de árboles queda como versión anterior");
    check(asInThesis("AOS con estado (Q-learning tabular)") == "AOS con estado (Q-learning tabular)", "el Q-learning tabular no");
    check(asInThesis("AOS con estado entrenado antes (crítico)") == "AOS con estado (versión anterior, entrenada antes)", "si el nombre ya lo decía, se dice una vez");
    check(asInThesis("¿Algún AOS supera a la mezcla afinada?") == "¿Algún AOS, con o sin estado, supera a la mezcla afinada?", "nunca «AOS» a secas");
    check(asInThesis("El cuadrado blanco es la mezcla por defecto. El cuadrado blanco es fijo") == "El cuadrado es la mezcla por defecto. El cuadrado es fijo", "ningún texto nombra un color que cambia con el tema");
    check(renameOps("cambiar tipo, activar/desactivar y constante tau") == "cambiar tipo de neurona, apagar o prender conexión y constante de tiempo", "tres operadores cambian de nombre");
    check(renameOps(renameOps("Cambiar tipo")) == "Cambiar tipo de neurona", "y no se cambian dos veces");
    check(markThesisAp("AP, crédito rango y linaje, β 0.8, desde la mala 6") == std::string(THESIS_AP) + ", desde la mala 6", "la variante de AP que usa la tesis lo dice");
    check(markThesisAp("AP, crédito rango y linaje, β 0.3") == "AP, crédito rango y linaje, β 0.3", "y las otras no");
    check(asInThesis(u8R"({"a":"2FDC9B","b":"#9085e9","c":"2FDC9B1"})") == u8R"({"a":"6fa38d","b":"#a99df6","c":"2FDC9B1"})", "sus colores, también");
    check(asInThesis(u8R"({"a":"2FDC9B","b":"Q-learning tabular"})") == u8R"({"a":"2FDC9B","b":"Q-learning tabular"})", "el verde vivo se respeta si el archivo trae al Q-learning");
    check(opOrder({"tau", "otro", "add_node", "perturb_w"}) == std::vector<size_t>({3, 2, 0, 1}), "los operadores van en el orden de la tesis, y al final los desconocidos");
    check(opWords("flip") == "invertir signo" && opWords("otro") == "otro", "sus nombres");
    float a[3], b[3]; armRoleColor(armRole("AOS con estado (versión anterior), desde la uniforme"), a); armRoleColor(armRole("AOS con estado (Q-learning tabular)"), b);
    check(a[1] < b[1], "las dos versiones del AOS con estado no comparten color");
}

int main(int argc, char** argv) {
    if (argc < 2) { std::fprintf(stderr, "uso: evoviz_tesis <carpeta vacía para probar>\n"); return 1; }
    fs::create_directories(argv[1]);
    for (auto& e : fs::directory_iterator(argv[1])) { (void)e; std::fprintf(stderr, "%s no está vacía\n", argv[1]); return 1; }
    testLoad(argv[1]); testNotes(argv[1]); testChanges(argv[1]); testUses(argv[1]); testTwoWindows(argv[1]); testNewestCopy(argv[1]); testText(); testNames();
    std::printf(bad ? "\n%d COSAS MAL\n" : "\nTodo bien\n", bad);
    return bad ? 1 : 0;
}
