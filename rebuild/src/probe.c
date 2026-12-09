/* Teste de compilacao do ambiente -- NAO e firmware.
 * So prova que o clang pi32v2 compila C. Quando o firmware comecar,
 * este arquivo da lugar ao main.c de verdade (aqui em rebuild/src/). */

__attribute__((used)) static const unsigned int tankos_probe = 0x544F53u;
