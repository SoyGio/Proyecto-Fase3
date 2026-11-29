import numpy as np
from sklearn.datasets import load_breast_cancer

datos = load_breast_cancer(as_frame=True)
X = datos.data
y = (datos.target == 0).astype(int)


def test_dimensiones_dataset():
    assert X.shape == (569, 30)


def test_datos_sin_nulos():
    assert not X.isnull().any().any()


def test_valores_finitos():
    assert np.isfinite(X.to_numpy()).all()


def test_clases_validas():
    assert set(y.unique()) == {0, 1}


def test_distribucion_clases():
    assert (y == 0).sum() == 357
    assert (y == 1).sum() == 212
