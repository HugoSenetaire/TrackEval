# This document describes the limitation I noticed in the scripts.

## Some issues with ```/sripts/```

### Importing trackeval module
Currently, in the scripts, the `trackeval` module is imported by modifying the `sys.path` to include the parent directory of the script. This is done with the following code:
```python
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))
```

This approach can lead to issues, especially if the script is run from a different working directory. A better approach would be to install the `trackeval` module in the Python environment using `pip` or `setuptools`. This way, the module can be imported directly without modifying the `sys.path`.

### Factorisation issue

The script are separated in different files for different datasets and corresponding default config. There is already *some* factorisation happening in the code with different modules for datasets and associated config, metrics and associated config, and evaluation code and associated config. 

However for some reason, they don't have a main script that would take care of running the evaluation for different datasets. Instead, there is a script called `run_mot_challenge.py` that is specifically made to run the MOT Challenge dataset, another one called `run_kitti.py` to run the KITTI dataset (only with 2d boxes), while the `run_kitti_mots.py` is used to run the KITTI MOTS dataset with segmentation...

A better design would be to have a single main script, e.g. `run_evaluation.py`, that could automatically run on different dataset. This would avoid code duplication and make it easier to maintain the codebase.

Right now, we will keep having one dataset per script to facilitate the change.


### Command-line overrides

The command-line argument parsing in `run_mot_challenge.py` is a bit clunky. It manually adds arguments for each setting in the default config, and then overrides the config with the command-line arguments.

When adding new arguments depending on the confing :
```python
    parser = argparse.ArgumentParser()
    for setting in config.keys():
        if type(config[setting]) == list or type(config[setting]) == type(None):
            parser.add_argument("--" + setting, nargs='+')
        else:
            parser.add_argument("--" + setting)
```
This approach has several limitations: 
- all argument are parsed as strings by argparse by default: **there is no type checking** for the command-line overrides. 
- There is no help message for each argument either.
- Handling of none values is a bit hacky, use ```config[setting] is None:``` would be better.

### A posteriori type checking

Type checking happens after parsing the arguments and is error prone:
- Boolean values are checked with:
```python
if args[setting] == 'True':
    x = True
elif args[setting] == 'False':
    x = False
```
which means that it is case sensitive ('true' or 'FALSE' would raise an exception), does not allow integer values (1 or 0). Usually, it would be better to have a `store_true`' or 'store_false' action in argparse for boolean values.

- Integer values are checked with:
```python
elif type(config[setting]) == type(1): # check for int, why not int ?
    x = int(args[setting])
```
What about other numeric types like float ? There is no check for float values at all.

- None values are checked with:
```python
elif type(args[setting]) == type(None):
    x = None
```
instead of args[setting] is None.

- There is a special case for `SEQ_INFO` that converts a list of strings into a dictionary with None which I don't understand the purpose of:
```python
elif setting == 'SEQ_INFO':
    x = dict(zip(args[setting], [None]*len(args[setting])))
```
- Then all the remaining types are considered as strings without any check.
```python
else:
    x= args[setting]
```



### Hardcoded acceptable metrics

In the code of `run_mot_challenge.py`, the list of acceptable metrics is hardcoded in the script:
```python
[trackeval.metrics.HOTA, ...]
```
Whenever you design a new metric, you have to remember to add it to this list. This is not very scalable and can lead to errors if you forget to do so (as I did with MaxSim...) and you have to do for all possible dataset scripts. I suppose the reason behind this design choice is that there are some metrics that are not compatible with some benchmark. For instance, if one consider only bounding box based metrics, then some of the segmentation metrics would not be compatible with MOT Challenge dataset. However, this can be handled in a better way. If one makes a mistake and add a non existing metric in the command line, the script will simply ignore it without any warning.

A better design would be to have a registry of available metrics in the `trackeval.metrics` module, and then dynamically load the metrics based on the config file. This way, you can easily add new metrics without modifying the main script.
    
### Standardisation of folder path for datasets and trackers:

In the current design, the path to each dataset is not standardised. 
For instance, in `run_mot_challenge.py`, the path to the MOT Challenge dataset is hardcoded as:
```python
DATASET_PATH = os.path.join(code_path, 'data/gt/mot_challenge/')
```
while for KITTI MOTS dataset, it is:
```python
DATASET_PATH = os.path.join(code_path, 'data/gt/kitti/kitti_2d_box_train/')
```
There are two issues with this setup:

1. It is not standardised across datasets. Each dataset has a different folder structure, which can be confusing for users.
2. There is no separation between the big data folder (where I would put all my datasets),and the remainder of the path ```'data/gt/mot_challenge/'```.

Similarly, the path to the tracker results is also not standardised. In `run_mot_challenge.py`, it is:
```python
TRACKER_PATH = os.path.join(code_path, 'data/tracker/mot_challenge/')
```
while for KITTI MOTS dataset, it is:
```python
TRACKER_PATH = os.path.join(code_path, 'data/tracker/kitti/kitti_2d_box_train/')
```


I would enforce a standardised folder structure for datasets. 
```<DATA_ROOT>/gt/<DATASET_NAME>/<SPLIT>``` for ground truth data and 
```<DATA_ROOT>/tracker/<DATASET_NAME>/<TRACKER_NAME>/<SPLIT>``` for tracker data.


```<DATA_ROOT>``` would either be defined at the shell level as an environment variable or could be passed as a command-line argument without the need to modify the rest of the path in each script.
```<DATASET_NAME>``` would be defined in the config file or as a command-line argument.


### Standardisation of dataset format

Each datasets has its own dataset class that needs to be reimplemented everytime a new dataset is added. This can lead to code duplication and maintenance issues.
One issue that I run into (because I worked by mistake on the `draft` branch rather than the `master` branch, and that led to an error) is that the `kitti_2d_box.py` and `mot_challenge_2d_box.py` datasets do not have the same time indexing. Kitti starts at 0 while MOT Challenge starts at 1. This led to an index error that was quite hard to debug because I was not aware of this difference.
In the master branch, we can see explicitely this difference :
```python
 # Check for any extra time keys
current_time_keys = [str( t+ 1) for t in range(num_timesteps)] # Note the +1 for MOT Challenge
extra_time_keys = [x for x in read_data.keys() if x not in current_time_keys]
if len(extra_time_keys) > 0:
    if is_gt:
        text = 'Ground-truth'
    else:
        text = 'Tracking'
    raise TrackEvalException(
        text + ' data contains the following invalid timesteps in seq %s: ' % seq + ', '.join(
            [str(x) + ', ' for x in extra_time_keys]))
```

while for KITTI:
```python
 # Check for any extra time keys
current_time_keys = [str(t) for t in range(num_timesteps)] # Note: no +1 for KITTI
extra_time_keys = [x for x in read_data.keys() if x not in current_time_keys]
if len(extra_time_keys) > 0:
    if is_gt:
        text = 'Ground-truth'
    else:
        text = 'Tracking'
    raise TrackEvalException(
        text + ' data contains the following invalid timesteps in seq %s: ' % seq + ', '.join(
            [str(x) + ', ' for x in extra_time_keys]))
```

A better design would be to enforce a single dataset format, with a standard time indexing (e.g.,everyone starting at 0) and using a flag in the dataset class that tells which kind of information is available (e.g., bounding boxes, segmentation masks, etc.).



## Proposed changes:

Create a single main script `run_evaluation.py` that takes as argument the dataset to evaluate on, and then load the corresponding dataset class and default config.

<!-- ### Hydra
- Use Hydra to handle configuration management and command-line overrides. This would simplify the code and make it more flexible, requires only some default config files for each dataset, metric, and tracker.


### Without Hydra  -->

#### Dataset config class:

```python
from dataclasses import dataclass
from typing import Optional, List, Protocol


@dataclass
class DatasetConfig:
    name: str
    dataset_folder: str
    data_path: str


class KittenConfig(DatasetConfig):
    name: str = "kitti"
    dataset_folder: str = "kitti_2d_box_train"
    data_path: str = "/path/to/dataset/gt/kitti/kitti_2d_box_train/"
    classes_to_eval: Optional[List[str]] = field(default_factory=lambda: ['car', 'pedestrian',])
    ...
```

Have a registry of dataset config classes to load them based on the config file.

#### Metric config class:

Unique name for each metric class with basic config in them.
Implement a metric registry in `trackeval.metrics` module to dynamically load metrics based on the config file, avoiding hardcoding them in the script.

```python
@dataclass
class BaseMetricConfig:
    name: str

@dataclass
class IdentityMetricConfig(BaseMetricConfig):
    name: str = "identity"
    param0: Optional[int] = 5
    param1: Optional[str] = "value"
```

#### Evaluator default config:
```python
@dataclass
class EvaluatorConfig:
    use_parallel: bool = False
    num_parallel_cores: int = 8
    break_on_error: bool = True
    ...
```


### Once the first option are setup :
Use parse_known_args only to get the metric names, dataset names and use the registries to get the default config for each of them. 

```python
parser = argparse.ArgumentParser()
parser.add_argument('--dataset_names', type=str, nargs='+', help='List of dataset names to evaluate on', choices=BaseDatasetConfig.registry.keys())
parser.add_argument('--metric_names', type=str, nargs='+', help='List of metric names to evaluate', choices=BaseMetricConfig.registry.keys())

args, unknown = parser.parse_known_args()
# Load default config for each dataset and metric
for dataset_name in args.dataset_names:
    add_args_from_dataset_config(parser, dataset_config_registry[dataset_name])
```

THe idea is that we need a specific identifier for each parameter of each metric and dataset to be able to override them from the command line. For instance, for the identity metric with a parameter called param0, we would have:

```python
def add_args_from_config(parser: argparse.ArgumentParser, config: BaseDatasetConfig,):
    for field in dataclasses.fields(config):
        field_name = field.name
        if field_name == 'name':
            continue
        field_type = field.type
        # Need some specific here for proper type checking :
        parser.add_argument(f'--dataset.{config.name}.{field_name}', type=field_type, help=f'Override for {config.name} dataset {field_name}')
        # Need some specific kwarfs for handling boolean, lists ...


```
    

Do the same thing for metrics !


#### Function that separates the different config parts and use the corresponding dataset file:
```python
import importlib

def get_datasets(args):
    dataset_list = []
    for dataset_name in args.dataset_names:
        dataset_config = {k: v for k, v in config.items() if k.startswith(f'dataset.{dataset_name}.')}
        # Remove prefix 'dataset.{dataset_name}.' from keys
        importlib.import_module(f'trackeval.datasets.{dataset_name}')
        dataset_list.append(dataset_class(dataset_config))
    return dataset_list
```


Same thing with the metrics.

#### Main script structure:
```python

if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--dataset_names', type=str, nargs='+', help='List of dataset names to evaluate on', choices=BaseDatasetConfig.registry.keys())
    parser.add_argument('--metric_names', type=str, nargs='+', help='List of metric names to evaluate', choices=BaseMetricConfig.registry.keys())

    args, unknown = parser.parse_known_args()
    
    # Load default config for each dataset and metric
    for dataset_name in args.dataset_names:
        add_args_from_dataset_config(parser, dataset_config_registry[dataset_name])
    
    for metric_name in args.metric_names:
        add_args_from_metric_config(parser, metric_config_registry[metric_name])
    
    # Parse all arguments including overrides
    args = parser.parse_args()
    
    # Separate config parts and instantiate dataset, metrics and evaluator
    datasets = get_datasets(args)
    metrics = get_metrics(args)
    evaluator = get_evaluator(args)
    
    # Run evaluation
    evaluator.evaluate(datasets, metrics)
```













