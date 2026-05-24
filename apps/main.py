class Vazifa:
    def __init__(self, nom, ustuvorlik, ijrochi):
        self.nom = nom
        self.ustuvorlik = ustuvorlik
        self.ijrochi = ijrochi

    def info(self):
        return f"Vazifa: {self.nom} | Ustuvorlik: {self.ustuvorlik} | Ijrochi: {self.ijrochi}"


class C2Tizim:
    def __init__(self):
        self.vazifalar = []

    def vazifa_qoshish(self, vazifa):
        self.vazifalar.append(vazifa)

    def saralash(self):
        self.vazifalar.sort(key=lambda x: x.ustuvorlik)

    def korsatish(self):
        print("---- Vazifalar ro'yxati ----")
        for v in self.vazifalar:
            print(v.info())

# Tizim yaratish
tizim = C2Tizim()

# Vazifalar qo'shish
tizim.vazifa_qoshish(Vazifa("Ma'lumotlarni yig'ish", 2, "Operator"))
tizim.vazifa_qoshish(Vazifa("Tahlil qilish", 1, "Analitik"))
tizim.vazifa_qoshish(Vazifa("Hisobot tayyorlash", 3, "Mutaxassis"))

tizim.saralash()
tizim.korsatish()