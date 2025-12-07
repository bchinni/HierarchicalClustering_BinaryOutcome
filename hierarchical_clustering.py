#!/usr/bin/env python3
"""
Hierarchical Clustering Analysis Tool

Performs agglomerative clustering with multiple linkage methods and metrics,
generates visualizations, and evaluates clustering performance.

Author: BChinni
Date: 2023-11-15
"""

import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
import seaborn as sns
from pathlib import Path
from typing import Tuple, List, Dict
from sklearn.cluster import AgglomerativeClustering
from sklearn.metrics import confusion_matrix, accuracy_score, adjusted_rand_score
from scipy.cluster.hierarchy import linkage, fcluster, dendrogram
from scipy.stats import ttest_ind


class HierarchicalClusteringAnalyzer:
    """Hierarchical clustering analysis with evaluation metrics."""
    
    def __init__(self, data_path: str, outcome_col: str = 'binary', 
                 output_dir: str = 'results'):
        """
        Initialize the analyzer.
        
        Args:
            data_path: Path to input Excel file
            outcome_col: Name of the outcome column
            output_dir: Directory for output files
        """
        self.data_path = data_path
        self.outcome_col = outcome_col
        self.output_dir = Path(output_dir)
        self.output_dir.mkdir(exist_ok=True)
        
        # Load and prepare data
        self.base_df = pd.read_excel(data_path)
        self.labels_true = self.base_df[outcome_col].values
        self.group_colors = self.base_df[outcome_col].map({0: 'blue', 1: 'red'})
        self.feature_data = self.base_df.drop(outcome_col, axis=1)
        
    def generate_clustermap(self, method: str, metric: str) -> None:
        """Generate and save a seaborn clustermap."""
        cluster_map = sns.clustermap(
            self.feature_data,
            method=method,
            metric=metric,
            row_colors=self.group_colors,
            cbar_pos=(0, .2, .03, .4),
            dendrogram_ratio=0.02,
            robust=True,
            figsize=(10, 10)
        )
        
        file_path = self.output_dir / f'{self.outcome_col}_clustermap_{method}_{metric}.png'
        cluster_map.savefig(file_path, dpi=300, bbox_inches='tight')
        plt.close('all')
        print(f"✓ Saved clustermap: {file_path.name}")
    
    def perform_clustering(self, method: str, metric: str) -> Dict:
        """
        Perform agglomerative clustering and calculate metrics.
        
        Returns:
            Dictionary containing clustering results and metrics
        """
        clusterer = AgglomerativeClustering(
            n_clusters=2,
            affinity=metric,
            linkage=method
        )
        predicted_labels = clusterer.fit_predict(self.feature_data)
        
        # Calculate metrics
        cm = confusion_matrix(self.labels_true, predicted_labels)
        tn, fp, fn, tp = cm.ravel()
        
        return {
            'Metric': metric,
            'Linkage Method': method,
            'True Negatives': tn,
            'False Positives': fp,
            'False Negatives': fn,
            'True Positives': tp,
            'Accuracy': accuracy_score(self.labels_true, predicted_labels),
            'Adjusted Rand Index': adjusted_rand_score(self.labels_true, predicted_labels),
            'Predicted Labels': predicted_labels
        }
    
    def run_comprehensive_analysis(self, 
                                   metrics: List[str] = None,
                                   methods: List[str] = None) -> pd.DataFrame:
        """
        Run clustering analysis with multiple metric/method combinations.
        
        Args:
            metrics: List of distance metrics (default: ['braycurtis', 'euclidean'])
            methods: List of linkage methods (default: ['complete', 'single', 'average'])
        
        Returns:
            DataFrame with results for all combinations
        """
        if metrics is None:
            metrics = ['braycurtis', 'euclidean']
        if methods is None:
            methods = ['complete', 'single', 'average']
        
        results = []
        total = len(metrics) * len(methods)
        current = 0
        
        print(f"\nRunning {total} clustering analyses...")
        
        for metric in metrics:
            for method in methods:
                current += 1
                print(f"[{current}/{total}] Processing: {method} linkage with {metric} metric")
                
                # Generate visualization
                self.generate_clustermap(method, metric)
                
                # Perform clustering
                result = self.perform_clustering(method, metric)
                results.append({k: v for k, v in result.items() if k != 'Predicted Labels'})
        
        results_df = pd.DataFrame(results)
        output_path = self.output_dir / f'{self.outcome_col}_all_results.xlsx'
        results_df.to_excel(output_path, index=False)
        print(f"\n✓ Comprehensive results saved: {output_path.name}")
        
        return results_df
    
    def generate_dendrogram(self, method: str = 'complete', 
                          metric: str = 'braycurtis') -> Tuple[np.ndarray, np.ndarray]:
        """
        Generate and save dendrogram with detailed analysis.
        
        Returns:
            Tuple of (linkage_matrix, cluster_assignments)
        """
        print(f"\nGenerating dendrogram: {method} linkage with {metric} metric...")
        
        # Compute linkage matrix
        linkage_matrix = linkage(self.feature_data, method=method, metric=metric)
        
        # Plot and save dendrogram
        plt.figure(figsize=(12, 8))
        dendrogram(linkage_matrix, labels=self.base_df.index)
        plt.title(f'Hierarchical Clustering Dendrogram\n{method.capitalize()} Linkage, {metric.capitalize()} Metric')
        plt.xlabel('Sample Index')
        plt.ylabel('Distance')
        
        output_path = self.output_dir / f'{self.outcome_col}_dendrogram_{method}_{metric}.png'
        plt.savefig(output_path, dpi=300, bbox_inches='tight')
        plt.close()
        print(f"✓ Dendrogram saved: {output_path.name}")
        
        # Assign clusters
        clusters = fcluster(linkage_matrix, t=2, criterion='maxclust')
        
        # Statistical test
        statistic, p_value = ttest_ind(clusters, self.labels_true)
        
        # Calculate final metrics
        cm = confusion_matrix(self.labels_true, clusters)
        tn, fp, fn, tp = cm.ravel()
        
        final_results = pd.DataFrame({
            'Outcome': [self.outcome_col],
            'Prevalence': [np.mean(self.labels_true)],
            'Metric': [metric],
            'Linkage Method': [method],
            'True Negatives': [tn],
            'False Positives': [fp],
            'False Negatives': [fn],
            'True Positives': [tp],
            'Accuracy': [accuracy_score(self.labels_true, clusters)],
            'Adjusted Rand Index': [adjusted_rand_score(self.labels_true, clusters)],
            'T-test Statistic': [statistic],
            'T-test P-value': [p_value]
        })
        
        output_path = self.output_dir / f'{self.outcome_col}_dendrogram_results.xlsx'
        final_results.to_excel(output_path, index=False)
        print(f"✓ Dendrogram metrics saved: {output_path.name}")
        
        # Save reordered data
        dend_output = dendrogram(linkage_matrix, no_plot=True)
        subject_order = dend_output['leaves']
        reordered_data = self.base_df.iloc[subject_order, :]
        
        if 'patient' in self.base_df.columns:
            output_cols = ['patient', self.outcome_col]
        else:
            output_cols = [self.outcome_col]
        
        output_path = self.output_dir / f'{self.outcome_col}_dendrogram_order.xlsx'
        reordered_data[output_cols].to_excel(output_path, index=True)
        print(f"✓ Reordered data saved: {output_path.name}")
        
        return linkage_matrix, clusters


def main():
    """Main execution function."""
    # Configuration
    DATA_PATH = 'data.xlsx'
    OUTCOME_COL = 'binary'
    OUTPUT_DIR = 'results'
    
    # Initialize analyzer
    analyzer = HierarchicalClusteringAnalyzer(
        data_path=DATA_PATH,
        outcome_col=OUTCOME_COL,
        output_dir=OUTPUT_DIR
    )
    
    # Run comprehensive analysis
    print("=" * 70)
    print("HIERARCHICAL CLUSTERING ANALYSIS")
    print("=" * 70)
    
    results = analyzer.run_comprehensive_analysis(
        metrics=['braycurtis', 'euclidean'],
        methods=['complete', 'single', 'average']
    )
    
    print("\n" + "=" * 70)
    print("SUMMARY OF RESULTS")
    print("=" * 70)
    print(results.to_string(index=False))
    
    # Generate detailed dendrogram analysis
    print("\n" + "=" * 70)
    print("DENDROGRAM ANALYSIS")
    print("=" * 70)
    
    linkage_matrix, clusters = analyzer.generate_dendrogram(
        method='complete',
        metric='braycurtis'
    )
    
    print("\n" + "=" * 70)
    print("ANALYSIS COMPLETE")
    print("=" * 70)
    print(f"All results saved to: {OUTPUT_DIR}/")


if __name__ == "__main__":
    main()