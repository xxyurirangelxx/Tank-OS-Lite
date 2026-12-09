#include "usbproto.h"

/* Sem libc (freestanding): helpers proprios, nada de string.h. */

static char s_rx[TANKOS_PROTO_MAX_LINE + 1u];
static uint32_t s_rx_len;
static bool s_overflow;
static bool s_boot_requested;
static uint32_t s_stat_rx;
static uint32_t s_stat_ok;
static uint32_t s_stat_err;

__attribute__((weak)) uint32_t tankos_proto_uptime_ms(void) {
    return 0;
}

void tankos_proto_init(void) {
    s_rx_len = 0;
    s_overflow = false;
    s_boot_requested = false;
    s_stat_rx = 0;
    s_stat_ok = 0;
    s_stat_err = 0;
}

bool tankos_proto_boot_requested(void) {
    return s_boot_requested;
}

void tankos_proto_clear_boot_request(void) {
    s_boot_requested = false;
}

static bool is_space(char c) {
    return c == ' ' || c == '\t';
}

/* Compara os primeiros n chars de s com a palavra, ignorando caixa. */
static bool eq_ci_n(const char *s, const char *word, uint32_t n) {
    for (uint32_t i = 0; i < n; i++) {
        char a = s[i];
        char b = word[i];
        if (b == '\0') {
            return false;
        }
        if (a >= 'a' && a <= 'z') {
            a = (char)(a - 'a' + 'A');
        }
        if (b >= 'a' && b <= 'z') {
            b = (char)(b - 'a' + 'A');
        }
        if (a != b) {
            return false;
        }
    }
    return word[n] == '\0';
}

static uint32_t put_str(char *out, size_t cap, uint32_t pos, const char *s) {
    while (*s != '\0' && pos + 1u < cap) {
        out[pos++] = *s++;
    }
    return pos;
}

static uint32_t put_u32(char *out, size_t cap, uint32_t pos, uint32_t v) {
    char digits[10];
    uint32_t n = 0;
    if (v == 0) {
        return put_str(out, cap, pos, "0");
    }
    while (v != 0 && n < sizeof(digits)) {
        digits[n++] = (char)('0' + (v % 10u));
        v /= 10u;
    }
    while (n != 0 && pos + 1u < cap) {
        out[pos++] = digits[--n];
    }
    return pos;
}

/* Escreve a resposta final: garante NUL dentro de cap. */
static size_t finish(char *out, size_t cap, uint32_t pos) {
    if (cap == 0) {
        return 0;
    }
    if (pos >= cap) {
        pos = (uint32_t)(cap - 1u);
    }
    out[pos] = '\0';
    return pos;
}

static size_t respond(char *out, size_t cap, const char *text) {
    return finish(out, cap, put_str(out, cap, 0, text));
}

static size_t respond_err(char *out, size_t cap, const char *code) {
    s_stat_err++;
    uint32_t pos = put_str(out, cap, 0, "ERR ");
    pos = put_str(out, cap, pos, code);
    return finish(out, cap, pos);
}

/* Processa a linha completa em s_rx[0..s_rx_len). Escreve a resposta
 * em out e retorna seu tamanho (0 = sem resposta). */
static size_t process_line(char *out, size_t cap) {
    const char *line = s_rx;
    uint32_t len = s_rx_len;

    /* Token do comando: ate o primeiro espaco/tab. */
    uint32_t cmd_len = 0;
    while (cmd_len < len && !is_space(line[cmd_len])) {
        cmd_len++;
    }
    if (cmd_len == 0) {
        return 0; /* linha so com espacos: ignora */
    }

    /* Resto depois do comando (argumentos), sem espacos ao redor. */
    uint32_t arg_at = cmd_len;
    while (arg_at < len && is_space(line[arg_at])) {
        arg_at++;
    }
    uint32_t arg_len = len - arg_at;
    while (arg_len > 0 && is_space(line[arg_at + arg_len - 1u])) {
        arg_len--;
    }

    s_stat_rx++;

    if (eq_ci_n(line, "ECHO", cmd_len)) {
        if (arg_len == 0) {
            return respond_err(out, cap, "bad_args");
        }
        s_stat_ok++;
        uint32_t pos = put_str(out, cap, 0, "ECHO ");
        for (uint32_t i = 0; i < arg_len && pos + 1u < cap; i++) {
            out[pos++] = line[arg_at + i];
        }
        return finish(out, cap, pos);
    }

    /* Todos os demais comandos nao aceitam argumentos. */
    if (arg_len != 0) {
        return respond_err(out, cap, "bad_args");
    }

    if (eq_ci_n(line, "PING", cmd_len)) {
        s_stat_ok++;
        return respond(out, cap, "PONG");
    }
    if (eq_ci_n(line, "VER", cmd_len)) {
        s_stat_ok++;
        return respond(out, cap, "VER TankOS-lite fw=" TANKOS_FW_VERSION " proto=1");
    }
    if (eq_ci_n(line, "MODEL", cmd_len)) {
        s_stat_ok++;
        return respond(out, cap, "MODEL Tank Mini (AC791N/WL82)");
    }
    if (eq_ci_n(line, "HELP", cmd_len)) {
        s_stat_ok++;
        return respond(out, cap, "HELP PING VER MODEL HELP STATUS ECHO BOOT");
    }
    if (eq_ci_n(line, "STATUS", cmd_len)) {
        s_stat_ok++;
        uint32_t pos = put_str(out, cap, 0, "STATUS rx=");
        pos = put_u32(out, cap, pos, s_stat_rx);
        pos = put_str(out, cap, pos, " ok=");
        pos = put_u32(out, cap, pos, s_stat_ok);
        pos = put_str(out, cap, pos, " err=");
        pos = put_u32(out, cap, pos, s_stat_err);
        pos = put_str(out, cap, pos, " uptime_ms=");
        pos = put_u32(out, cap, pos, tankos_proto_uptime_ms());
        return finish(out, cap, pos);
    }
    if (eq_ci_n(line, "BOOT", cmd_len)) {
        s_stat_ok++;
        s_boot_requested = true;
        return respond(out, cap, "BOOT ok");
    }

    return respond_err(out, cap, "unknown_command");
}

size_t tankos_proto_feed(uint8_t byte, char *resp, size_t resp_cap) {
    if (byte == '\r') {
        return 0; /* tolera CRLF: '\r' nunca faz parte da linha */
    }
    if (byte != '\n') {
        if (s_overflow) {
            return 0;
        }
        if (s_rx_len < TANKOS_PROTO_MAX_LINE) {
            s_rx[s_rx_len++] = (char)byte;
        } else {
            s_overflow = true;
        }
        return 0;
    }

    /* Fim de linha. */
    if (s_overflow) {
        s_overflow = false;
        s_rx_len = 0;
        s_stat_rx++;
        return respond_err(resp, resp_cap, "line_too_long");
    }
    if (s_rx_len == 0) {
        return 0; /* linha vazia: sem resposta */
    }
    s_rx[s_rx_len] = '\0';
    size_t n = process_line(resp, resp_cap);
    s_rx_len = 0;
    return n;
}
