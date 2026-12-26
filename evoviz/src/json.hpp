// evoviz: JSON mínimo (lectura y escritura) para el catálogo, los manifiestos y los ajustes. Sin dependencias.
#pragma once
#include <algorithm>
#include <cmath>
#include <cstdio>
#include <cstdlib>
#include <string>
#include <utility>
#include <vector>

namespace evoviz {

struct Json {
    enum Type { Null, Bool, Num, Str, Arr, Obj } type = Null;
    bool b = false; double n = 0; std::string s;
    std::vector<Json> a; std::vector<std::pair<std::string, Json>> o;

    Json() = default;
    Json(bool v) : type(Bool), b(v) {}
    Json(double v) : type(Num), n(v) {}
    Json(int v) : type(Num), n(v) {}
    Json(const char* v) : type(Str), s(v) {}
    Json(const std::string& v) : type(Str), s(v) {}
    static Json object() { Json j; j.type = Obj; return j; }
    static Json array() { Json j; j.type = Arr; return j; }

    bool isNull() const { return type == Null; }
    bool isObj() const { return type == Obj; }
    bool isArr() const { return type == Arr; }
    size_t size() const { return type == Arr ? a.size() : type == Obj ? o.size() : 0; }
    const Json& operator[](const char* key) const {
        static const Json none;
        if (type == Obj) for (auto& kv : o) if (kv.first == key) return kv.second;
        return none;
    }
    const Json& operator[](const std::string& key) const { return (*this)[key.c_str()]; }
    const Json& at(size_t i) const { static const Json none; return type == Arr && i < a.size() ? a[i] : none; }
    bool has(const char* key) const { return !(*this)[key].isNull(); }
    double num(double def = 0) const { return type == Num ? n : type == Bool ? (b ? 1.0 : 0.0) : def; }
    int i(int def = 0) const { return type == Num ? static_cast<int>(std::llround(n)) : def; }
    bool boolean(bool def = false) const { return type == Bool ? b : type == Num ? n != 0 : def; }
    std::string str(const std::string& def = "") const { return type == Str ? s : def; }

    Json& set(const std::string& key, Json v) {
        type = Obj;
        for (auto& kv : o) if (kv.first == key) { kv.second = std::move(v); return *this; }
        o.emplace_back(key, std::move(v)); return *this;
    }
    Json& push(Json v) { type = Arr; a.push_back(std::move(v)); return *this; }
    Json& drop(const std::string& key) {
        o.erase(std::remove_if(o.begin(), o.end(), [&](const std::pair<std::string, Json>& kv) { return kv.first == key; }), o.end());
        return *this;
    }

    std::string dump(int indent = -1, int depth = 0) const {
        std::string out;
        auto nl = [&](int d) { if (indent >= 0) { out += '\n'; out.append(static_cast<size_t>(indent * d), ' '); } };
        switch (type) {
            case Null: out = "null"; break;
            case Bool: out = b ? "true" : "false"; break;
            case Num: { char buf[40]; if (std::isfinite(n) && n == std::floor(n) && std::fabs(n) < 1e15) std::snprintf(buf, sizeof buf, "%.0f", n); else if (std::isfinite(n)) std::snprintf(buf, sizeof buf, "%.10g", n); else std::snprintf(buf, sizeof buf, "null"); out = buf; break; }
            case Str: out = quote(s); break;
            case Arr:
                out = "[";
                for (size_t k = 0; k < a.size(); k++) { if (k) out += ','; nl(depth + 1); out += a[k].dump(indent, depth + 1); }
                if (!a.empty()) nl(depth);
                out += "]"; break;
            case Obj:
                out = "{";
                for (size_t k = 0; k < o.size(); k++) { if (k) out += ','; nl(depth + 1); out += quote(o[k].first); out += indent >= 0 ? ": " : ":"; out += o[k].second.dump(indent, depth + 1); }
                if (!o.empty()) nl(depth);
                out += "}"; break;
        }
        return out;
    }

    static Json parse(const std::string& text, std::string* err = nullptr) {
        size_t p = 0; Json j; std::string e;
        if (!value(text, p, j, e, 0)) { if (err) *err = e + " (posición " + std::to_string(p) + ")"; return Json(); }
        return j;
    }

private:
    static std::string quote(const std::string& s) {
        std::string q = "\"";
        for (unsigned char c : s) {
            if (c == '"') q += "\\\""; else if (c == '\\') q += "\\\\"; else if (c == '\n') q += "\\n"; else if (c == '\t') q += "\\t"; else if (c == '\r') q += "\\r";
            else if (c < 0x20) { char b[8]; std::snprintf(b, sizeof b, "\\u%04x", c); q += b; } else q += static_cast<char>(c);
        }
        return q + "\"";
    }
    static void ws(const std::string& t, size_t& p) { while (p < t.size() && (t[p] == ' ' || t[p] == '\n' || t[p] == '\t' || t[p] == '\r')) p++; }
    static void utf8(std::string& out, unsigned cp) {
        if (cp < 0x80) out += static_cast<char>(cp);
        else if (cp < 0x800) { out += static_cast<char>(0xC0 | (cp >> 6)); out += static_cast<char>(0x80 | (cp & 0x3F)); }
        else if (cp < 0x10000) { out += static_cast<char>(0xE0 | (cp >> 12)); out += static_cast<char>(0x80 | ((cp >> 6) & 0x3F)); out += static_cast<char>(0x80 | (cp & 0x3F)); }
        else { out += static_cast<char>(0xF0 | (cp >> 18)); out += static_cast<char>(0x80 | ((cp >> 12) & 0x3F)); out += static_cast<char>(0x80 | ((cp >> 6) & 0x3F)); out += static_cast<char>(0x80 | (cp & 0x3F)); }
    }
    static bool string(const std::string& t, size_t& p, std::string& out, std::string& e) {
        if (p >= t.size() || t[p] != '"') { e = "se esperaba una cadena"; return false; }
        p++;
        while (p < t.size() && t[p] != '"') {
            if (t[p] == '\\' && p + 1 < t.size()) {
                char c = t[p + 1]; p += 2;
                if (c == 'n') out += '\n'; else if (c == 't') out += '\t'; else if (c == 'r') out += '\r'; else if (c == 'b') out += '\b'; else if (c == 'f') out += '\f';
                else if (c == 'u' && p + 4 <= t.size()) {
                    unsigned cp = static_cast<unsigned>(std::strtoul(t.substr(p, 4).c_str(), nullptr, 16)); p += 4;
                    if (cp >= 0xD800 && cp < 0xDC00 && p + 6 <= t.size() && t[p] == '\\' && t[p + 1] == 'u') {
                        unsigned lo = static_cast<unsigned>(std::strtoul(t.substr(p + 2, 4).c_str(), nullptr, 16)); p += 6;
                        cp = 0x10000 + ((cp - 0xD800) << 10) + (lo - 0xDC00);
                    }
                    utf8(out, cp);
                } else out += c;
            } else out += t[p++];
        }
        if (p >= t.size()) { e = "cadena sin cerrar"; return false; }
        p++; return true;
    }
    static bool value(const std::string& t, size_t& p, Json& j, std::string& e, int depth) {
        if (depth > 64) { e = "demasiado anidado"; return false; }
        ws(t, p);
        if (p >= t.size()) { e = "fin inesperado"; return false; }
        char c = t[p];
        if (c == '{') {
            j.type = Obj; p++; ws(t, p);
            if (p < t.size() && t[p] == '}') { p++; return true; }
            while (true) {
                ws(t, p); std::string key; if (!string(t, p, key, e)) return false;
                ws(t, p); if (p >= t.size() || t[p] != ':') { e = "falta ':'"; return false; } p++;
                Json v; if (!value(t, p, v, e, depth + 1)) return false;
                j.o.emplace_back(std::move(key), std::move(v));
                ws(t, p); if (p < t.size() && t[p] == ',') { p++; continue; }
                if (p < t.size() && t[p] == '}') { p++; return true; }
                e = "falta ',' o '}'"; return false;
            }
        }
        if (c == '[') {
            j.type = Arr; p++; ws(t, p);
            if (p < t.size() && t[p] == ']') { p++; return true; }
            while (true) {
                Json v; if (!value(t, p, v, e, depth + 1)) return false;
                j.a.push_back(std::move(v));
                ws(t, p); if (p < t.size() && t[p] == ',') { p++; continue; }
                if (p < t.size() && t[p] == ']') { p++; return true; }
                e = "falta ',' o ']'"; return false;
            }
        }
        if (c == '"') { j.type = Str; return string(t, p, j.s, e); }
        if (t.compare(p, 4, "true") == 0) { j.type = Bool; j.b = true; p += 4; return true; }
        if (t.compare(p, 5, "false") == 0) { j.type = Bool; j.b = false; p += 5; return true; }
        if (t.compare(p, 4, "null") == 0) { j.type = Null; p += 4; return true; }
        if (t.compare(p, 3, "NaN") == 0) { j.type = Null; p += 3; return true; }          // Python escribe NaN / Infinity
        if (t.compare(p, 8, "Infinity") == 0) { j.type = Null; p += 8; return true; }
        if (t.compare(p, 9, "-Infinity") == 0) { j.type = Null; p += 9; return true; }
        char* end = nullptr; double v = std::strtod(t.c_str() + p, &end);
        if (end == t.c_str() + p) { e = "valor inesperado"; return false; }
        j.type = Num; j.n = v; p = static_cast<size_t>(end - t.c_str()); return true;
    }
};

} // namespace evoviz
