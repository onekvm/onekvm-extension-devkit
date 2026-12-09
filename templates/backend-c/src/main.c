// SPDX-License-Identifier: MIT
// Command methods for __ID__: status, increment and reset. The extension host
// runs one method per process inside the extension sandbox, writes the JSON
// request to stdin and returns the single JSON value printed on stdout.
#define _GNU_SOURCE
#include <errno.h>
#include <fcntl.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/file.h>
#include <sys/stat.h>
#include <sys/wait.h>
#include <unistd.h>

#define MAX_COUNT 1000000000UL

// Tell the local screen that the state changed. Devices without a screen have
// no such service, so a failure is ignored.
static void notify_screen(void) {
    pid_t pid = fork();
    if (pid == 0) {
        int null = open("/dev/null", O_WRONLY | O_CLOEXEC);
        if (null >= 0) {
            dup2(null, STDOUT_FILENO);
            dup2(null, STDERR_FILENO);
        }
        execl("/usr/bin/busctl", "busctl", "--system", "call", "org.onekvm.ScreenDisplay",
              "/org/onekvm/ScreenDisplay", "org.onekvm.ScreenDisplay", "Refresh", (char *)NULL);
        _exit(127);
    }
    if (pid > 0) {
        int status;
        while (waitpid(pid, &status, 0) < 0 && errno == EINTR) {
        }
    }
}

// Consume the request even when the method takes no arguments.
static int drain_request(void) {
    char buffer[4096];
    size_t total = 0;
    for (;;) {
        ssize_t length = read(STDIN_FILENO, buffer, sizeof(buffer));
        if (length < 0 && errno == EINTR) continue;
        if (length < 0) return -1;
        if (length == 0) return 0;
        total += (size_t)length;
        if (total > (1U << 20)) return -1;
    }
}

// Reads the "step" setting. Use a JSON library such as json-c for real settings.
static unsigned long read_step(void) {
    const char *directory = getenv("ONEKVM_EXTENSION_CONFIG");
    char path[4096], text[8192];
    if (!directory || snprintf(path, sizeof(path), "%s/config.json", directory) >= (int)sizeof(path))
        return 1;
    FILE *file = fopen(path, "re");
    if (!file) return 1;
    size_t length = fread(text, 1, sizeof(text) - 1, file);
    fclose(file);
    text[length] = '\0';
    const char *key = strstr(text, "\"step\"");
    const char *colon = key ? strchr(key + 6, ':') : NULL;
    if (!colon) return 1;
    unsigned long value = strtoul(colon + 1, NULL, 10);
    return value >= 1 && value <= 10 ? value : 1;
}

static unsigned long read_count(int directory) {
    char text[32] = {0};
    int file = openat(directory, "count", O_RDONLY | O_CLOEXEC | O_NOFOLLOW);
    if (file < 0) return 0;
    ssize_t length = read(file, text, sizeof(text) - 1);
    close(file);
    if (length <= 0) return 0;
    char *end;
    errno = 0;
    unsigned long value = strtoul(text, &end, 10);
    return errno || end == text || value > MAX_COUNT ? 0 : value;
}

static int save_count(int directory, unsigned long value) {
    char text[32], temporary[64];
    int length = snprintf(text, sizeof(text), "%lu\n", value);
    snprintf(temporary, sizeof(temporary), "count.%ld.new", (long)getpid());
    int file = openat(directory, temporary, O_WRONLY | O_CREAT | O_EXCL | O_CLOEXEC | O_NOFOLLOW, 0600);
    if (file < 0) return -1;
    int ok = write(file, text, (size_t)length) == length && fsync(file) == 0;
    close(file);
    if (!ok || renameat(directory, temporary, directory, "count") < 0 || fsync(directory) < 0) {
        unlinkat(directory, temporary, 0);
        return -1;
    }
    return 0;
}

int main(int argc, char **argv) {
    if (argc != 2 || (strcmp(argv[1], "status") && strcmp(argv[1], "increment") && strcmp(argv[1], "reset"))) {
        fputs("usage: __ID__ status|increment|reset\n", stderr);
        return 2;
    }
    if (drain_request() < 0) {
        fputs("cannot read the request\n", stderr);
        return 1;
    }
    const char *path = getenv("ONEKVM_EXTENSION_DATA");
    if (!path || !*path) {
        fputs("the extension data directory is required\n", stderr);
        return 1;
    }
    if (mkdir(path, 0700) < 0 && errno != EEXIST) {
        perror("create the data directory");
        return 1;
    }
    int directory = open(path, O_RDONLY | O_DIRECTORY | O_CLOEXEC | O_NOFOLLOW);
    if (directory < 0) {
        perror("open the data directory");
        return 1;
    }
    // Serialize concurrent calls from the web page and the screen.
    int lock = openat(directory, "count.lock", O_RDWR | O_CREAT | O_CLOEXEC | O_NOFOLLOW, 0600);
    if (lock < 0 || flock(lock, LOCK_EX) < 0) {
        perror("lock the counter");
        return 1;
    }
    unsigned long count = read_count(directory);
    int changed = 0;
    if (!strcmp(argv[1], "increment")) {
        count = (count + read_step()) % MAX_COUNT;
        changed = 1;
    } else if (!strcmp(argv[1], "reset")) {
        count = 0;
        changed = 1;
    }
    if (changed && save_count(directory, count) < 0) {
        perror("save the counter");
        return 1;
    }
    close(lock);
    close(directory);
    // Notify after the commit so every reader sees the new value.
    if (changed) notify_screen();
    printf("{\"count\":%lu}\n", count);
    return 0;
}
