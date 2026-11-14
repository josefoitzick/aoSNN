#include "proc.hpp"
#include <cerrno>
#include <csignal>
#include <cstring>
#include <fcntl.h>
#include <poll.h>
#include <sys/wait.h>
#include <unistd.h>

namespace evoviz {

std::string shellQuote(const std::string& s) {
    std::string q = "'";
    for (char c : s) { if (c == '\'') q += "'\\''"; else q += c; }
    return q + "'";
}

int runProcess(const std::vector<std::string>& argv, const std::function<void(const std::string&)>& on_line,
               const std::atomic<bool>* cancel, const std::string& cwd) {
    if (argv.empty()) return -1;
    int fd[2];
    if (pipe(fd) != 0) return -1;
    pid_t pid = fork();
    if (pid < 0) { close(fd[0]); close(fd[1]); return -1; }
    if (pid == 0) {
        setpgid(0, 0);
        if (!cwd.empty() && chdir(cwd.c_str()) != 0) _exit(126);
        int devnull = open("/dev/null", O_RDONLY);
        if (devnull >= 0) dup2(devnull, STDIN_FILENO);
        dup2(fd[1], STDOUT_FILENO); dup2(fd[1], STDERR_FILENO);
        close(fd[0]); close(fd[1]);
        std::vector<char*> args;
        for (auto& a : argv) args.push_back(const_cast<char*>(a.c_str()));
        args.push_back(nullptr);
        execvp(args[0], args.data());
        const char* msg = "no se pudo ejecutar el programa\n";
        if (write(STDERR_FILENO, argv[0].c_str(), argv[0].size()) < 0 || write(STDERR_FILENO, ": ", 2) < 0 || write(STDERR_FILENO, msg, std::strlen(msg)) < 0) {}
        _exit(127);
    }
    close(fd[1]);
    std::string buf; char chunk[4096]; bool cancelled = false, eof = false, reaped = false; int status = 0;
    auto flush = [&](bool all) {
        size_t start = 0;
        for (size_t i = 0; i < buf.size(); i++) {
            if (buf[i] == '\n' || buf[i] == '\r') { if (i > start && on_line) on_line(buf.substr(start, i - start)); start = i + 1; }
        }
        buf.erase(0, start);
        if (all && !buf.empty()) { if (on_line) on_line(buf); buf.clear(); }
    };
    while (!eof) {
        struct pollfd p = {fd[0], POLLIN, 0};
        int r = poll(&p, 1, 100);
        if (cancel && cancel->load() && !cancelled) { cancelled = true; kill(-pid, SIGTERM); }
        if (r > 0) {
            ssize_t n = read(fd[0], chunk, sizeof chunk);
            if (n > 0) { buf.append(chunk, static_cast<size_t>(n)); flush(false); }
            else if (n == 0 || (errno != EINTR && errno != EAGAIN)) eof = true;
        } else if (r < 0 && errno != EINTR) eof = true;
        else if (r == 0 && waitpid(pid, &status, WNOHANG) == pid) {
            // el proceso terminó pero alguien heredó la tubería (p. ej. el maestro de conexión de ssh): leer lo que quede y salir
            reaped = true; eof = true;
            fcntl(fd[0], F_SETFL, O_NONBLOCK);
            ssize_t n;
            while ((n = read(fd[0], chunk, sizeof chunk)) > 0) buf.append(chunk, static_cast<size_t>(n));
        }
    }
    flush(true);
    close(fd[0]);
    if (!reaped) while (waitpid(pid, &status, 0) < 0 && errno == EINTR) {}
    if (cancelled) return -2;
    if (WIFEXITED(status)) return WEXITSTATUS(status);
    return -1;
}

} // namespace evoviz
