import os
from sqlalchemy import create_engine, Column, Integer, String, Float, Boolean, DateTime, ForeignKey, Table
from sqlalchemy.orm import declarative_base, sessionmaker, relationship
from datetime import datetime
import random 

DATABASE_FILE = 'research.db' 
SQLITE_URL = f"sqlite:///{DATABASE_FILE}"
engine = create_engine(SQLITE_URL)
Base = declarative_base()
Session = sessionmaker(bind=engine)


# ----------------------------------------------------
# Krok 5.1: Definicja tabeli asocjacyjnej M2M
# ----------------------------------------------------
experiment_subject_association = Table('experiment_subject_association', Base.metadata,
    Column('experiment_id', Integer, ForeignKey('experiments.id'), primary_key=True),
    Column('subject_id', Integer, ForeignKey('subjects.id'), primary_key=True)
)


class Experiment(Base):
    __tablename__ = 'experiments'
    id = Column(Integer, primary_key=True)
    title = Column(String)
    created_at = Column(DateTime, default=datetime.utcnow)
    type = Column(Integer)
    finished = Column(Boolean, default=False)

    data_points = relationship("DataPoint", back_populates="experiment", cascade="all, delete-orphan")

    # ----------------------------------------------------
    # Krok 5.2: Relacja Wiele-do-Wielu (nowa)
    # ----------------------------------------------------
    subjects = relationship(
        "Subject",
        secondary=experiment_subject_association,
        back_populates="experiments"
    )

    def __repr__(self):
        return (f"<Experiment(id={self.id}, title='{self.title[:20]}...', "
                f"finished={self.finished}, points={len(self.data_points)}, "
                f"subjects={len(self.subjects)})>")


class DataPoint(Base):
    __tablename__ = 'data_points'
    id = Column(Integer, primary_key=True)
    real_value = Column(Float)
    target_value = Column(Float)

    experiment_id = Column(Integer, ForeignKey('experiments.id'))

    experiment = relationship("Experiment", back_populates="data_points")

    def __repr__(self):
        return (f"<DataPoint(id={self.id}, real={self.real_value:.2f}, "
                f"target={self.target_value:.2f}, exp_id={self.experiment_id})>")


# ----------------------------------------------------
# Krok 4: Nowa tabela Subject
# ----------------------------------------------------
class Subject(Base):
    __tablename__ = 'subjects'
    id = Column(Integer, primary_key=True)
    gdpr_accepted = Column(Boolean, default=False, nullable=False)

    experiments = relationship(
        "Experiment",
        secondary=experiment_subject_association,
        back_populates="subjects"
    )

    def __repr__(self):
        return f"<Subject(id={self.id}, gdpr_accepted={self.gdpr_accepted})>"


def run_crud_operations():
    session = Session()
    print("\n--- Rozpoczynam operacje CRUD (z relacjami M2M) ---")
    
    # ----------------------------------------------------
    # Krok 1. Dodaj 2 wiersze do tabeli Experiments.
    # ----------------------------------------------------
    print("\n1. Dodawanie 2 wierszy do tabeli Experiments...")
    
    experiment_1 = Experiment(
        title="Badanie wpływu leku X na tętno", 
        type=1
    )
    experiment_2 = Experiment(
        title="Badanie porównawcze diety Y i Z", 
        type=2
    )
    
    session.add_all([experiment_1, experiment_2])
    session.commit() 
    print(f"   Dodano: {experiment_1}")
    print(f"   Dodano: {experiment_2}")
    
    # ----------------------------------------------------
    # Krok 2. Dodaj 10 wierszy do tabeli DataPoints.
    # ----------------------------------------------------
    print("\n2. Dodawanie 10 wierszy do tabeli DataPoints...")
    
    data_points = []
    for i in range(10):
        real = random.uniform(50.0, 100.0)
        target = random.uniform(60.0, 90.0)
        assigned_experiment = experiment_1 if i < 7 else experiment_2 

        data_points.append(DataPoint(
            real_value=real, 
            target_value=target, 
            experiment=assigned_experiment
        ))
        
    session.add_all(data_points)
    session.commit() 
    print(f"   Dodano 10 punktów pomiarowych (7 do Exp 1, 3 do Exp 2).")

    # ----------------------------------------------------
    # Krok 2.5. Dodaj 'Subjects' i połącz je z 'Experiments' (M2M)
    # ----------------------------------------------------
    print("\n2.5. Dodawanie 3 wierszy do tabeli Subjects i tworzenie relacji M2M...")
    
    subject_1 = Subject(gdpr_accepted=True)
    subject_2 = Subject(gdpr_accepted=False)
    subject_3 = Subject(gdpr_accepted=True)
    
    experiment_1.subjects.append(subject_1)
    experiment_1.subjects.append(subject_2)
    
    experiment_2.subjects.append(subject_2)
    experiment_2.subjects.append(subject_3)
    
    session.add_all([subject_1, subject_2, subject_3])
    session.commit()
    print("   Dodano 3 uczestników i połączono z eksperymentami.")
    print(f"   {subject_1} uczestniczy w {len(subject_1.experiments)} eksperymentach.")
    print(f"   {subject_2} uczestniczy w {len(subject_2.experiments)} eksperymentach.")
    print(f"   {subject_3} uczestniczy w {len(subject_3.experiments)} eksperymentach.")

    # ----------------------------------------------------
    # Krok 3. Pobierz dodane dane i wyświetl informacje o nich.
    # ----------------------------------------------------
    print("\n3. Pobieranie i wyświetlanie danych...")
    experiments = session.query(Experiment).all()
    print(f"   Zaraportowane eksperymenty (liczba: {len(experiments)}):")
    for exp in experiments:
        print(f"     -> {exp}")

        for sub in exp.subjects:
            print(f"        -> Powiązany: {sub}")
            
    points = session.query(DataPoint).all()
    print(f"   Punkty pomiarowe (liczba: {len(points)}):")
    for point in points:
        print(f"     -> {point}")
        
    subjects = session.query(Subject).all()
    print(f"   Uczestnicy (liczba: {len(subjects)}):")
    for sub in subjects:
        print(f"     -> {sub}")
        
    # ----------------------------------------------------
    # Krok 4. Zaktualizuj wszystkie wiersze Experiments
    # ----------------------------------------------------
    print("\n4. Aktualizowanie tabeli Experiments (ustawienie finished=True)...")
    
    num_updated = session.query(Experiment).update({Experiment.finished: True})
    session.commit()
    print(f"   Zaktualizowano {num_updated} wierszy. Weryfikacja:")
    
    updated_experiments = session.query(Experiment).all()
    for exp in updated_experiments:
        print(f"     -> {exp}")
        
    # ----------------------------------------------------
    # Krok 5. Usuń wszystkie wiersze ze wszystkich tabel.
    # ----------------------------------------------------
    print("\n5. Usuwanie wszystkich wierszy ze wszystkich tabel...")
    
    deleted_points = session.query(DataPoint).delete()
    session.execute(experiment_subject_association.delete())
    deleted_subjects = session.query(Subject).delete()
    deleted_experiments = session.query(Experiment).delete()
    
    session.commit()
    
    print(f"   Usunięto {deleted_experiments} wierszy z Experiments.")
    print(f"   Usunięto {deleted_subjects} wierszy z Subjects.")
    print(f"   Usunięto {deleted_points} wierszy z DataPoints.")
    
    session.close()
    print("--- Operacje CRUD zakończone pomyślnie ---")


if __name__ == "__main__":
    print("Uruchamianie skryptu CRUD...")
    print(f"Korzystam z bazy danych: {DATABASE_FILE}")
    print("Upewnij się, że baza danych jest aktualna (uruchom 'poetry run alembic upgrade head').")
    
    run_crud_operations()