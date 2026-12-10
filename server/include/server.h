#pragma once

#include "config.h"

char* rpc_format_body(char* state, char* title_id, int user_id, char* user_name);

int rpc_listen(config_t* config);
