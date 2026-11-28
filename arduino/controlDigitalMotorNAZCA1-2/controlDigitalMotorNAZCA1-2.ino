// NAZCA · Control individual de dos motores por porcentaje (0–100 %)
//
// Comandos por Serial (9600 baud, cada uno terminado en salto de línea):
//   A<n>  -> Motor 1 (pin 6) al n %     ej.  A45
//   B<n>  -> Motor 2 (pin 9) al n %     ej.  B80
//   S     -> Apagar ambos motores
//   ?     -> Informar estado
//   P     -> Latido del panel. Al recibir el primero se activa el apagado
//            automático: si pasan 1,5 s sin ningún comando, ambos motores
//            se apagan.
// Respuesta a cada comando válido:  M1:<n>|M2:<n>
//
// Desde el Monitor Serie: elige "Nueva línea" como fin de línea.

const int motor1Pin = 6;
const int motor2Pin = 9;
const unsigned long TIEMPO_SIN_LATIDO_MS = 1500;

int pct1 = 0;
int pct2 = 0;

bool vigilancia = false;          // se activa con el primer "P"
unsigned long ultimoComando = 0;

char linea[12];
byte largo = 0;
bool desbordado = false;

int aPwm(int porcentaje) {
  return (porcentaje * 255L + 50) / 100;   // 0–100 % -> 0–255, redondeado
}

void aplicar() {
  analogWrite(motor1Pin, aPwm(pct1));
  analogWrite(motor2Pin, aPwm(pct2));
}

void informar() {
  Serial.print("M1:");
  Serial.print(pct1);
  Serial.print("|M2:");
  Serial.println(pct2);
}

// Acepta solo dígitos y un valor entre 0 y 100.
bool leerPorcentaje(const char *texto, int &salida) {
  if (*texto == '\0') return false;
  int valor = 0;
  for (; *texto; texto++) {
    if (*texto < '0' || *texto > '9') return false;
    valor = valor * 10 + (*texto - '0');
    if (valor > 100) return false;
  }
  salida = valor;
  return true;
}

void procesar() {
  linea[largo] = '\0';
  char comando = toupper(linea[0]);
  int valor;

  if ((comando == 'A' || comando == 'B') && leerPorcentaje(linea + 1, valor)) {
    if (comando == 'A') pct1 = valor;
    else pct2 = valor;
    aplicar();
    informar();
  } else if (comando == 'S' && largo == 1) {
    pct1 = 0;
    pct2 = 0;
    aplicar();
    informar();
  } else if (comando == 'P' && largo == 1) {
    vigilancia = true;
    informar();
  } else if (comando == '?' && largo == 1) {
    informar();
  } else {
    Serial.println(F("Error: usa A0-A100, B0-B100, S o ?"));
  }
}

void setup() {
  pinMode(motor1Pin, OUTPUT);
  pinMode(motor2Pin, OUTPUT);
  aplicar();                       // ambos en 0 %

  Serial.begin(9600);
  Serial.println(F("NAZCA - CONTROL INDIVIDUAL DE DOS MOTORES"));
  Serial.println(F("A<0-100> motor 1 | B<0-100> motor 2 | S apagar ambos | ? estado"));
  informar();
}

void loop() {
  while (Serial.available() > 0) {
    char c = Serial.read();
    if (c == '\r' || c == ' ') continue;

    if (c == '\n') {
      if (largo > 0 && !desbordado) {
        ultimoComando = millis();
        procesar();
      }
      largo = 0;
      desbordado = false;
    } else if (largo < sizeof(linea) - 1) {
      linea[largo++] = c;
    } else {
      desbordado = true;           // línea demasiado larga: se descarta
    }
  }

  // Apagado automático si el panel deja de comunicarse.
  if (vigilancia && millis() - ultimoComando > TIEMPO_SIN_LATIDO_MS) {
    vigilancia = false;
    if (pct1 != 0 || pct2 != 0) {
      pct1 = 0;
      pct2 = 0;
      aplicar();
      Serial.println(F("Apagado automatico: sin latido del panel"));
      informar();
    }
  }
}
