#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <unistd.h>
#include <sys/stat.h>
#include <errno.h>

#include "ini.h"
#include "config.h"
#include "utils.h"

#define CONFIG_FORMAT \
    "[config]\n" \
    "version = %d\n" \
    "\n" \
    "[server]\n" \
    "port = %d\n"
    
int rpc_init_config(config_t* cfg) {
    if (!rpc_has_config() && rpc_write_config(cfg) != 0) {
        rpc_log("ps5-discord-rpc: failed to write default config! the payload will now exit.");
        return -1;
    }

    if (ini_parse(CONFIG_LOCATION, rpc_config_handler, cfg) < 0) {
        rpc_log("ps5-discord-rpc: failed to parse config - please check for any syntax errors and resend the payload.");
        return -1;
    }

    if (cfg->port < 1 || cfg->port > 65535) {
        rpc_log("ps5-discord-rpc: invalid server port provided! must be a number between 1-65535. the payload will now exit.");
        return -1;
    }

    if (cfg->version < CONFIG_VERSION) {
        rpc_migrate_config(cfg);
    }

    if (cfg->version > CONFIG_VERSION) {
        rpc_log("ps5-discord-rpc: unsupported config version %d. the payload will now exit.", cfg->version);
        return -1;
    }

    return 0;
}

int rpc_migrate_config(config_t* cfg) {
    return 0;
}

int rpc_config_handler(void* v, const char* section, const char* name, const char* value) {
    config_t* cfg = (config_t*) v;

    #define MATCH(s, n) strcmp(section, s) == 0 && strcmp(name, n) == 0

    if (MATCH("config", "version")) {
        cfg->version = atoi(value);
    }
    else if (MATCH("server", "port")) {
        cfg->port = atoi(value);
    }
    else {
        return 0;
    }

    return 1;
}

int rpc_has_config(void) {
    if (access(CONFIG_LOCATION, F_OK) == 0) {
        return 1;
    } else {
        return 0;
    }
}

int rpc_write_config(const config_t* cfg) {
    if (mkdir(CONFIG_FOLDER, 0755) != 0 && errno != EEXIST) {
        return -1;
    }

    FILE* f = fopen(CONFIG_LOCATION, "wx");
    if (!f) {
        return -1;
    }

    fprintf(f, CONFIG_FORMAT,
        CONFIG_VERSION,
        cfg->port
    );

    int result = ferror(f) ? -1 : 0;
    if (fclose(f) != 0) {
        result = -1;
    }

    return result;
}