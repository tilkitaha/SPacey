# SPacey ile ilk deneyin

## 1. Panelde bir hipotez kur

SPacey.html dosyasını tarayıcıda aç. İnceleme payı %20 iken model 1.465 kaydın 1.423 tanesini doğru seçiyor. Bu, doğrulanmış 2.746 gezegenin yalnızca %51,8’ine karşılık geliyor. İnceleme payını %40’a çıkarmadan önce precision ve recall değerlerinin hangi yönde değişeceğini tahmin et. Sonra panelden kontrol et.

## 2. İki oranı kendin hesapla

Proje dizininde Python ile çalıştır.

```python
import pandas as pd
d = pd.read_csv("results/validation.csv")
top = d.nlargest(len(d)//5, "trees")
print("Precision", top.y.mean())
print("Recall", top.y.sum()/d.y.sum())
print("Yanlış pozitifler", len(top)-top.y.sum())
```

Bir mülakatta “%97,1 doğruluk” deme. Bu oran yalnızca sıralamanın ilk beşte biri için precision. Bir yöntem seçmek için hangi hatanın daha pahalı olduğuna karar vermen gerekir.

## 3. Kendi katkını ekle

Ayrı bir Git dalında train.py içindeki FEATURES listesinden koi_model_snr değişkenini çıkar. Aynı katlarla yeniden çalıştır. results/metrics.csv dosyasında AP değerini eski sonuçla karşılaştır. Önce orijinal dosyaları sakla. Tahminler değişeceği için eski sayısal regresyon testi hata verebilir. Testi silmeden farkı yorumla. Paneldeki sabit açıklamaları yeni sonuçlarla güncellemeden bu deneyi yayımlama.

## 4. Mülakat provası

- Birden çok sinyali olan yıldızları neden aynı grupta tutuyorsun?
- koi_pdisposition sütununu model girdisi yaparsan sonuç neden yanıltıcı olabilir?
- Yeni adayların gerçek başarısını ölçmek için hangi bağımsız gözlemlere ihtiyaç var?
- Lojistik regresyon ile ağaçların farklı sıraladığı üç adayı incele. Hangi özellikleri karşılaştırırsın?

İlk deneyini kendi cümlelerinle, önceki ve yeni metrikler ve bir sınırlama ile birlikte belgele.
