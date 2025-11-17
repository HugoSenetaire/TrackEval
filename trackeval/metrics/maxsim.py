import numpy as np
from ._base_metric import _BaseMetric
from .. import _timing


class MaxSim(_BaseMetric):
    def __init__(self, config=None):
        super().__init__()
        self.float_fields = ['maximum_similarity_accross_ids']
        self.fields = self.float_fields
        self.summary_fields = self.fields

    @_timing.time
    def eval_sequence(self, data):
        """
        Calculates maximum similarity between any gt_ids and any tracker_ids for one sequence.
        """

        # Initialise results
        res = {}
        for field in self.fields:
            res[field] = 0.0
           
        # Return result quickly if tracker or gt sequence is empty
        if data['num_tracker_dets'] == 0 or data['num_gt_dets'] == 0:
            res['maximum_similarity_accross_ids'] = 0.0 # No detections to compare
            return res


        for t, (tracker_ids_t, gt_ids_t, similarity_scores_t) in enumerate(zip(data['tracker_ids'], data['gt_ids'], data['similarity_scores'])):
            if len(tracker_ids_t)==0 or len(gt_ids_t)==0:
                continue
            # similarity scores sometimes is a 2D array, sometimes a single value, sometimes None (if no detections)
            res['maximum_similarity_accross_ids'] = max(res['maximum_similarity_accross_ids'], np.max(similarity_scores_t))
        return res
    
    def combine_sequences(self, all_res):
        """Average the maximum similarity per sequence"""
        res = {}
        for field in self.float_fields:
            res[field] = np.mean([all_res[k][field] for k in all_res.keys()])
        return res

    def combine_classes_class_averaged(self, all_res):
        """Ignores class averaging for MaxSim as this is a maximum per sequence metric"""
        raise ValueError('MaxSim has no meaningful class averaging')

    
    def combine_classes_det_averaged(self, all_res):
        """Ignores detection averaging for MaxSim as this is a maximum per sequence metric"""
        raise ValueError('MaxSim has no meaningful detection averaging')
    
        