/*
 * Lab locker, level 3: no stored password. A key is valid if it passes a
 * math check, and the binary is stripped, so function names are gone.
 * Lesson: rename and retype in Ghidra until the check reads like math, then
 * either write a key generator or patch the branch.
 *
 * Key format: NNNN-NNNN. With A = first group and B = second group,
 * the key is valid when A >= 1000 and B == (A * 7 + 1337) % 10000.
 */
#include <stdio.h>
#include <string.h>

static void read_line(char *buf, size_t size)
{
    if (fgets(buf, (int)size, stdin) == NULL)
        buf[0] = '\0';
    buf[strcspn(buf, "\r\n")] = '\0';
}

/* Parse four ASCII digits; returns -1 if any character isn't a digit. */
static int parse4(const char *p)
{
    int value = 0;
    int i;

    for (i = 0; i < 4; i++) {
        if (p[i] < '0' || p[i] > '9')
            return -1;
        value = value * 10 + (p[i] - '0');
    }
    return value;
}

static int check_key(const char *key)
{
    int a, b;

    if (strlen(key) != 9 || key[4] != '-')
        return 0;
    a = parse4(key);
    b = parse4(key + 5);
    if (a < 1000 || b < 0)
        return 0;
    return b == (a * 7 + 1337) % 10000;
}

int main(void)
{
    char key[64];

    printf("Lab locker, level 3\nKey (NNNN-NNNN): ");
    fflush(stdout);
    read_line(key, sizeof key);

    if (check_key(key)) {
        puts("Access granted.");
        return 0;
    }
    puts("Access denied.");
    return 1;
}
