import numpy as np

def evaluate_classification(actual, predicted):
    actual = np.asarray(actual)
    predicted = np.asarray(predicted)
    tp = np.sum((predicted==1)&(actual==1))
    fp = np.sum((predicted==1)&(actual==0))
    fn = np.sum((predicted==0)&(actual==1))
    tn = np.sum((predicted==0)&(actual==0))
    accuracy = (tp+tn)/(tp+fp+fn+tn)
    precision = tp/(tp+fp) if tp+fp else 0.0
    recall = tp/(tp+fn) if tp+fn else 0.0
    f1 = 2*precision*recall/(precision+recall) if precision+recall else 0.0
    return {"accuracy":accuracy,"precision":precision,"recall":recall,"f1":f1,"tp":int(tp),"fp":int(fp),"fn":int(fn),"tn":int(tn)}