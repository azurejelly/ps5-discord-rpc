#include <signal.h>
#include <string.h>
#include <unistd.h>

#include <microhttpd.h>
#include <jansson.h>

#include "app.h"
#include "server.h"
#include "config.h"
#include "user.h"
#include "utils.h"

static enum MHD_Result handle_request(
    void *cls,
    struct MHD_Connection *connection,
    const char *url,
    const char *method,
    const char *version,
    const char *upload_data,
    size_t *upload_data_size,
    void **connection_ctx
) {
    (void)cls;
    (void)url;
    (void)version;
    (void)upload_data;

    if (*connection_ctx == NULL) {
        *connection_ctx = connection;
        return MHD_YES;
    }

    if (*upload_data_size != 0) {
        *upload_data_size = 0;
        return MHD_YES;
    }

    if (strcmp(method, MHD_HTTP_METHOD_GET) != 0 &&
        strcmp(method, MHD_HTTP_METHOD_HEAD) != 0) {
        return MHD_NO;
    }

    char* body = rpc_format_body("logged_out", NULL, NO_ACTIVE_USER, NULL);
    int user_id = NO_ACTIVE_USER;
    int forced_offline = 0;

    sceUserServiceGetForegroundUser(&user_id);
    sceUserServiceGetAppearOfflineSetting(user_id, &forced_offline); // follow the "Appear Offline" setting on activated accounts
    
    // rpc_log("forced_offline = %d", forced_offline);
    // rpc_log("sceUserServiceGetForegroundUser = %d", sceUserServiceGetForegroundUser(&user_id));
    // rpc_log("user_id = 0x%x | %d", user_id, user_id);

    if (user_id != NO_ACTIVE_USER || !forced_offline) {
        char user_name[32] = FALLBACK_USERNAME;
        sceUserServiceGetUserName(user_id, &user_name[0], sizeof(user_name));

        int app_id = sceSystemServiceGetAppIdOfRunningBigApp();
        body = rpc_format_body("idle", NULL, user_id, user_name);

        if (app_id >= 0) {
            char title_id[16] = {0};

            if (sceSystemServiceGetAppTitleId(app_id, &title_id[0]) == 0) {
                body = rpc_format_body("playing", title_id, user_id, user_name);
            } else {
                rpc_log("ps5-discord-rpc: could not obtain title id! this is a bug!\napp_id = 0x%x | %d", app_id, app_id);
            }
        }
    }

    if (body == NULL) {
        return MHD_NO;
    }

    struct MHD_Response *response = MHD_create_response_from_buffer(strlen(body), (void*)body, MHD_RESPMEM_MUST_FREE);

    if (response == NULL) {
        free(body);
        return MHD_NO;  
    }

    MHD_add_response_header(response, "Content-Type", "application/json");
    enum MHD_Result result = MHD_queue_response(
        connection,
        MHD_HTTP_OK,
        response
    );

    MHD_destroy_response(response);
    return result;
}

char* rpc_format_body(char* state, char* title_id, int user_id, char* user_name) {
    // https://jansson.readthedocs.io/en/latest/apiref.html#building-values
    json_error_t err;
    json_t* user = json_pack_ex(&err, 0,
        "{s:i, s:o}",
        "id", user_id,
        "name", user_name
            ? json_string(user_name)
            : json_null()
    );

    if (user == NULL) {
        rpc_log("ps5-discord-rpc: failed to build user object, line %d, col %d: %s", err.line, err.column, err.text);
        return NULL;
    }

    json_t* root = json_pack_ex(&err, 0,
        "{s:s, s:o, s:o}",
        "state", state,
        "title_id", title_id
            ? json_string(title_id)
            : json_null(),
        "user", user
    );

    if (root == NULL) {
        rpc_log("ps5-discord-rpc: failed to build root object, line %d, col %d: %s", err.line, err.column, err.text);
        return NULL;
    }

    char* str = json_dumps(root, JSON_INDENT(4));
    json_decref(root);

    if (str == NULL) {
        rpc_log("ps5-discord-rpc: JSON serialization has failed! this is a bug!");
        return NULL;
    }

    return str;
}

int rpc_listen(config_t* cfg)
{
    signal(SIGPIPE, SIG_IGN);
    sceUserServiceInitialize(NULL);

    struct MHD_Daemon *daemon = MHD_start_daemon(
        MHD_USE_INTERNAL_POLLING_THREAD,
        cfg->port,
        NULL,
        NULL,
        &handle_request,
        NULL,
        MHD_OPTION_END
    );

    if (daemon == NULL) {
        rpc_log("ps5-discord-rpc failed to start! is something already running on port %d?", cfg->port);
        return -1;
    }
    
    rpc_log("ps5-discord-rpc by azurejelly\nlistening on port %d", cfg->port);

    for (;;) {
        pause();
    }

    sceUserServiceTerminate();
    MHD_stop_daemon(daemon);
    return 0;
}