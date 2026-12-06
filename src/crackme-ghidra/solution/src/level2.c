/*
 * Lab locker, level 2: the password is XOR-encoded, so `strings` won't find it.
 * Lesson: read the check in the decompiler, find the key, and decode the bytes.
 */
#include <stdio.h>
#include <string.h>

#define KEY 0x5A

/* "sybil-sees-all", each byte XOR 0x5A */
static const unsigned char secret[] = {
    0x29, 0x23, 0x38, 0x33, 0x36, 0x77, 0x29, 0x3f, 0x3f, 0x29, 0x77, 0x3b, 0x36, 0x36,
};

static void read_line(char *buf, size_t size)
{
    if (fgets(buf, (int)size, stdin) == NULL)
        buf[0] = '\0';
    buf[strcspn(buf, "\r\n")] = '\0';
}

int check_password(const char *input)
{
    size_t i;

    if (strlen(input) != sizeof secret)
        return 0;
    for (i = 0; i < sizeof secret; i++) {
        if ((unsigned char)(input[i] ^ KEY) != secret[i])
            return 0;
    }
    return 1;
}

int main(void)
{
    char input[64];

    printf("Lab locker, level 2\nPassword: ");
    fflush(stdout);
    read_line(input, sizeof input);

    if (check_password(input)) {
        puts("Access granted.");
        return 0;
    }
    puts("Access denied.");
    return 1;
}
