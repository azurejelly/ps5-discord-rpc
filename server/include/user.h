#pragma once

#include <stdio.h>

#define NO_ACTIVE_USER -1
#define FALLBACK_USERNAME "unknown"

int sceUserServiceInitialize(void *);

int sceUserServiceGetForegroundUser(int *user);

int sceUserServiceGetUserName(int id, char *userName, const size_t size);

int sceUserServiceGetAppearOfflineSetting(int id, int* setting);

int sceUserServiceTerminate(void);