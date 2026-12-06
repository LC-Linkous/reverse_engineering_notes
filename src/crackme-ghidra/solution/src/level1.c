/*
 * Lab locker, level 1: the password is stored as plain text.
 * Lesson: always run `strings` (or Ghidra's Defined Strings window) first.
 */
#include <stdio.h>
#include <string.h>

static void read_line(char *buf, size_t size)
{
    if (fgets(buf, (int)size, stdin) == NULL)
        buf[0] = '\0';
    buf[strcspn(buf, "\r\n")] = '\0';
}

int check_password(const char *input)
{
    return strcmp(input, "ghidra-is-free") == 0;
}

int main(void)
{
    char input[64];

    printf("Lab locker, level 1\nPassword: ");
    fflush(stdout);
    read_line(input, sizeof input);

    if (check_password(input)) {
        puts("Access granted.");
        return 0;
    }
    puts("Access denied.");
    return 1;
}
