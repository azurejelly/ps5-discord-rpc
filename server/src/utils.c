#include <strings.h>
#include <stdarg.h>
#include <stdio.h>

#include "utils.h"

// notify code is mostly from the ps5-payload-sdk samples
// https://github.com/ps5-payload-dev/sdk/blob/f5d40f02770e9b0001dd9e18056eca70b3da8b40/samples/notify_debug/main.c
typedef struct notify_request {
  char useless1[45];
  char message[3075];
} notify_request_t;

int sceKernelSendNotificationRequest(int, notify_request_t*, size_t, int);

void rpc_log(const char* fmt, ...) {
    notify_request_t req;
    va_list args;

    bzero(&req, sizeof(req));

    va_start(args, fmt);
    vsnprintf(req.message, sizeof(req.message), fmt, args);
    va_end(args);

    sceKernelSendNotificationRequest(0, &req, sizeof(req), 0);
}
