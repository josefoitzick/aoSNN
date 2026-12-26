// evoviz: la pestaña «Tesis», sin nada gráfico. El contrato con los programas que arman los datos está en docs/tesis.md.
//   Tesis     lo que trae tesis.json (lo genera tools/tesis/construye.py): capítulos, elementos, calendario, glosario y referencias
//   Notes     el avance y las notas del autor (mis_notas.json)
//   Uses      cómo era cada elemento cuando el autor se lo llevó al informe (mis_usos.json), y changesSince(), que dice qué cambió desde entonces
//             Esos dos archivos son lo único que la app escribe en la carpeta de la tesis
//   y de paso: el buscador sin acentos, las tablas como texto para pegar y abrir archivos con el programa de siempre
#pragma once
#include <map>
#include <set>
#include <string>
#include <vector>
#include "json.hpp"

namespace evoviz {

std::string tesisDir();         // evoviz/tesis, o $EVOVIZ_TESIS
std::string informeDir();       // la carpeta informe_tesis al lado del repositorio, o $EVOVIZ_INFORME

// ---------------------------------------------------------------- lo que trae tesis.json

struct TsBlock { std::string title, text; };
struct TsNumber { std::string name, value, ci, n, source, due; };              // due: cuándo llega, si todavía no está
struct TsTable {
    std::vector<std::string> columns; std::string align;                    // align: una letra por columna, l c r
    std::vector<std::vector<std::string>> rows; std::string note, latex, markdown;
    std::set<int> bold;                                                     // filas destacadas
    bool empty() const { return columns.empty() && rows.empty(); }
    size_t width() const;                                                   // columnas de verdad: las filas pueden traer más que el encabezado
    const std::string& cell(size_t row, size_t col) const;                  // "" si esa fila es más corta
    char alignOf(size_t col) const;
    std::string tsv() const;                                                // para pegar en Excel, en Calc o en una tabla de Word
    std::string asLatex() const;                                            // la del archivo; si no viene, una armada aquí
    std::string asMarkdown() const;
};
// Qué abrir en Explicar o en Corridas desde una ficha
struct TsLink {
    enum Kind { None, Story, Cell, Folder } kind = None;
    std::string text, robot, folder, env; std::vector<std::string> arms;
    int question = 0, path = 0, phase = 0, kase = 0, mix = 0;               // question: 1 a 5, como se ven en Explicar
};
struct TsFiles { std::string pdf, svg, png, html, tex, csv, md; };          // relativos a informeDir()

enum class TsKind { Figure, Table, Diagram, Formula, Text, Operator, Question };
enum class TsState { Ready, Running, Draft, Missing };                      // listo, en_curso, borrador, falta

struct TsItem {
    std::string id, chapter, number, title, brief, answer, due, updated, chart, caption, runs, section;
    std::string latex;                                                      // sus fórmulas, listas para pegar
    TsKind kind = TsKind::Text; TsState state = TsState::Ready;
    bool has_fig = false; int fig_w = 0, fig_h = 0;                         // 0 = no lo dice: manda el tamaño de la imagen
    std::string fig_print;                                                  // la huella de la figura: si cambia, es otra imagen
    std::vector<TsBlock> blocks; std::vector<std::string> yes, no, careful; // qué se puede escribir, qué no, y con qué hay que tener ojo
    std::vector<std::string> data, tags, related; std::vector<TsNumber> numbers;
    TsTable table; TsLink link; TsFiles files;
    size_t print = 0;                                                       // huella del contenido: para avisar qué cambió
    std::string plain() const;                                              // el texto de la ficha, para copiarlo
};
struct TsChapter {
    std::string id, number, name, detail; bool support = false;             // support: Operadores, Defensa… (no son capítulos del informe)
    std::vector<std::string> planned;                                       // los ids previstos; los que no están entre los elementos faltan por armar
    std::string word;                                                       // el capítulo como documento de Word, relativo a informeDir(); "" si no hay
};
struct TsDue { std::string what, when, state; std::vector<std::string> items; };
struct TsTerm { std::string term, text; std::vector<std::string> items; };
struct TsRef { std::string key, brief, text, why, bib, url; };              // brief: «Stanley y Miikkulainen (2002)»

struct Tesis {
    std::string date, title, main; std::vector<std::string> phrases;        // main: el elemento de la figura principal
    std::vector<TsChapter> chapters; std::vector<TsItem> items;
    std::vector<TsDue> dues; std::vector<TsTerm> terms; std::vector<TsRef> refs;
    std::string signs;                                                      // los signos poco comunes que usa, para el atlas de fuentes
    std::string page, word, overleaf;                                       // la tesis entera, para el navegador, para Word y para Overleaf; "" si no está

    bool load(const std::string& file, std::string& err);                   // si falla deja todo como estaba
    const TsItem* find(const std::string& id) const;
    const TsChapter* chapter(const std::string& id) const;
    std::vector<const TsItem*> of(const std::string& chapter) const;        // sus elementos, en orden
};

const char* kindName(TsKind k);         // «Figura», «Tabla»…
std::string label(const TsItem& it);    // «Figura 6.4», «Tabla 6.2»: como va en el informe, donde un diagrama también es una figura; sin número, sólo qué es
const char* stateName(TsState s);       // «Listo», «En curso»…

// ---------------------------------------------------------------- lo que escribe la app en la carpeta de la tesis

// Un archivo del autor, que no se puede volver a generar. Por eso: se escribe en un archivo temporal y se renombra; antes de escribir se vuelve a leer y
// sólo cambian los elementos tocados aquí; y si el archivo no se puede leer, primero se guarda una copia.
class OwnFile {
protected:
    bool read(Json& root, std::string& err) const;                          // un archivo que no existe es uno en blanco, no un error
    // Para escribir encima. false: no se pudo leer ni guardar una copia. unsaved: qué queda sin guardar, para decirlo
    bool readToWrite(Json& root, const std::string& unsaved, std::string& notice) const;
    // ¿Lo borraron con la app abierta, por ejemplo al limpiar el repositorio? Entonces se olvida del archivo y no de lo leído: se vuelve a escribir entero
    bool vanished(long long s, bool had) { if (s != 0 || !had) return false; stamp = 0; return lost = true; }
    std::string path; long long stamp = 0; bool lost = false;
};

struct TsNote { int progress = 0; std::string text, date; };                // progress: 0 sin usar, 1 en borrador, 2 escrito

// El avance y las notas del autor (mis_notas.json)
class Notes : OwnFile {
public:
    bool open(const std::string& file, std::string& err);
    const TsNote& at(const std::string& id) const;
    void setProgress(const std::string& id, int p);
    void setText(const std::string& id, const std::string& t);
    bool dirty() const { return lost || !touched.empty(); }
    bool save(std::string& notice);                                         // false: no se pudo (queda pendiente). notice: qué decirle al autor, o vacío
    bool poll();                                                            // vuelve a leer si otro programa cambió el archivo; true si cambió algo
private:
    std::map<std::string, TsNote> notes, disk; std::set<std::string> touched;      // disk: como estaban en el archivo la última vez; touched: las que faltan guardar
};

// ---------------------------------------------------------------- qué cambió desde que el autor se lo llevó

// Cómo era un elemento cuando se lo llevó: sólo lo que va al informe. La fecha, el número de figura, el estado y los enlaces no están, porque si
// cambian no hay nada que corregir en lo escrito.
struct TsTaken {
    std::string date, answer, caption, latex, figure;                       // figure: su huella; "" si no había figura, "?" si no se sabe cuál era
    std::vector<TsBlock> blocks; std::vector<std::string> yes; TsTable table;
};
TsTaken takenFrom(const TsItem& it);

struct TsPiece { std::string text; bool changed = false; };                 // un trozo de una frase (entre dos trozos va un espacio), y si cambió
using TsPhrase = std::vector<TsPiece>;
// Un antes y un ahora. name: la casilla de la tabla («Repartir parejo, Hopper (m)»). Si un lado está vacío, la frase es nueva o ya no está
struct TsDiff { std::string name; TsPhrase before, now; };
// Una parte de la ficha que cambió. brief: cómo se la nombra en el aviso; note: lo que no se puede mostrar como un antes y un ahora
struct TsPart { std::string name, brief, note; std::vector<TsDiff> diffs; };
struct TsChanges {
    std::string date; std::vector<TsPart> parts;                            // date: cuándo se lo llevó
    std::string summary() const;                                            // «la figura, el pie y 2 números de la tabla»
};
TsChanges changesSince(const TsTaken& was, const TsItem& now);

// Lo que el autor se llevó (mis_usos.json). Se anota una vez y no se renueva sola: si algo cambió, sigue avisando hasta que él diga que lo puso al día
class Uses : OwnFile {
public:
    bool open(const std::string& file, std::string& err);
    const TsTaken* at(const std::string& id) const;                         // nullptr: no se lo ha llevado
    bool take(const TsItem& it);                                            // false: ya estaba anotado, y se queda como estaba
    void renew(const TsItem& it);                                           // «Ya lo puse al día»
    void put(const std::string& id, TsTaken t);                             // «Deshacer»: vuelve a valer lo de antes
    void forget(const std::string& id);                                     // vuelve a «Sin usar»
    bool dirty() const { return lost || !pending.empty(); }
    bool save(std::string& notice);
    bool poll();
private:
    enum class Want { Take, Renew, Forget };
    std::map<std::string, TsTaken> taken; std::map<std::string, Want> pending;
};

// ---------------------------------------------------------------- texto

std::string fold(const std::string& s);                                     // minúsculas y sin acentos, para buscar
int matchScore(const std::string& name, const std::string& text, const std::vector<std::string>& words);      // 0 = no calza; los tres ya pasados por fold()
std::vector<std::string> splitWords(const std::string& s);
std::string longDate(const std::string& iso);                               // «2026-12-25 22:40» -> «25 de diciembre, 22:40»

// ---------------------------------------------------------------- archivos

long long fileStamp(const std::string& path);                               // cambia si cambia el archivo; 0 = no existe
extern bool NO_EXTERNAL;                                                    // evoviz_shot: no abrir nada en la pantalla del autor
// Abre un archivo, una carpeta o una dirección http(s) con el programa de siempre (xdg-open), sin pasar por una shell
bool openExternal(const std::string& target, std::string& err);
std::string programFor(const std::string& mime);                            // con qué se abre un tipo de archivo en este equipo; "" si no hay con qué
// Si el autor escribió en un documento de informe_tesis, construye.py no lo pisa y deja lo nuevo al lado, como «… (nuevo)». Cuál de ellos trae lo de ahora
std::string newestCopy(const std::string& dir, const std::string& rel);

} // namespace evoviz
