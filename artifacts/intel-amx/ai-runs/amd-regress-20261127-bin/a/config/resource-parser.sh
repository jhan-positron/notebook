#!/bin/bash

# Shell script to parse system resource configurations from a YAML file.
#
# USAGE:
# 1. Make the script executable: chmod +x resource-parser.sh
# 2. Source the script into your current shell or another script:
#    source resource-parser.sh
# 3. Call the functions as needed with the YAML file path as the first argument.
#
# TOP LEVEL FUNCTIONS:
#   yaml_get_server_type <yaml_file>
#       - Determines the current system's server type by comparing its hardware
#         (vendor, physical cores, NUMA nodes) against definitions in <yaml_file>.
#       - Outputs the matching server type name or an error if no match is found.
#
#   yaml_get_resource [--peer] <yaml_file> <instance_id> <num_total_instances> <resource_key>
#       - Fetches a comma-delimited string of resource items for a given instance.
#       - <resource_key> can be: devices, rinzler_cores, tron_cores, dev_cores,
#         or numa_nodes (which refers to the slice-to-NUMA mapping array).
#       - It determines the relevant slices for the instance and collects the
#         corresponding items from the specified <resource_key>'s array in the YAML.
#       - Optional --peer flag: returns the peer hardware threads for core-based
#         resources (tron_cores, rinzler_cores, dev_cores). For SMT-enabled systems,
#         this calculates the sibling HT on the same physical core.
#
#   yaml_get_platform_cores <yaml_file>
#       - Fetches the platform_cores array for the current server type (determined
#         by yaml_get_server_type) and outputs its elements as a single
#         comma-delimited string.
#
# SUB-FUNCTIONS (which could be used directly as needed):
#   yaml_get_server_types <yaml_file>
#       - Lists all defined server type names from the YAML file.
#
#   yaml_get_server_param <yaml_file> <server_type> <param_key>
#       - Gets a specific top-level parameter for a given <server_type>.
#       - <param_key> can be: vendor, num_numa_nodes, physical_cores,
#         description, instance_slices.
#       - For instance_slices, it outputs each element of the array on a new line.
#
#   yaml_get_slices <yaml_file> <instance_id> <num_total_instances>
#       - Calculates and outputs the slice indices for a specific <instance_id>
#         (0-indexed) given a <num_total_instances> configuration.
#       - It uses the server type determined by yaml_get_server_type and the
#         instance_slices array from the YAML.
#
# GENERAL NOTES:
# - All functions output results to STDOUT. Errors/warnings go to STDERR.
# - Functions return 0 on success and non-zero on failure.
# - `yq` (Mike Farah version) is a dependency. A version-pinned binary ships
#   in this repo at bin/yq; the script prepends bin/ to PATH when sourced from
#   a checkout so callers don't need a system-wide install.

_rp_dir="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
if [[ -x "$_rp_dir/../bin/yq" ]]; then
  PATH="$_rp_dir/../bin:$PATH"
fi
unset _rp_dir

if ! command -v yq &> /dev/null; then
  echo "Error: yq is not installed or not in PATH." >&2
  echo "Please install yq (e.g., from https://github.com/mikefarah/yq/)." >&2
  echo "'sudo snap install yq' works if you don't care to parse /etc files." >&2
fi

# yaml_file_check() - Verifies file is accessible which includes being readable
# and not blocked by Snap confinement.  If either of these checks fails, it prints
# a detailed error message and exits the script.  This prevents difficult-to-debug
# errors when a script relies on `yq` to access system-level configuration files.
#
# @param $1: The path to the YAML file.
yaml_file_check() {
  local filepath="$1"
  if [[ ! -r "$filepath" ]]; then
    echo "Error: Configuration file not found or not readable: $filepath" >&2
    return 1
  fi
  if command -v yq &> /dev/null && [[ "$(readlink -f "$(command -v yq)")" == *snap* ]]; then
    local abspath
    abspath=$(readlink -f "$filepath")
    if [[ "$abspath" != /home/* ]]; then
      echo "Error: 'yq' is installed as a snap package and cannot access files outside of your home directory." >&2
      echo "The file '$filepath' cannot be accessed due to snap's security sandbox." >&2
      echo "Please install 'yq' using a different method, such as downloading it directly:" >&2
      echo "sudo wget https://github.com/mikefarah/yq/releases/latest/download/yq_linux_amd64 -O /usr/local/bin/yq && sudo chmod +x /usr/local/bin/yq" >&2
      return 1
    fi
  fi
}

# Usage: yaml_get_server_types <file>
# Returns a list of server types defined in the YAML file.
yaml_get_server_types() {
  local file="$1"
  yaml_file_check "$file" || return 1
  [[ -z "$file" ]] && {
    echo "Usage: yaml_get_server_types <file>" >&2
    return 1
  }
  yq '.server_types | keys | .[]' "$file"
}

# Function to get a specific scalar parameter (vendor, num_numa_nodes, physical_cores) for a server type.
# Usage: yaml_get_server_param <yaml_file> <server_type> <param_key>
yaml_get_server_param() {
  local yaml_file="$1"
  local server_type="$2"
  local param_key="$3"
  yaml_file_check "$yaml_file" || return 1
  [[ -z "$yaml_file" || -z "$server_type" || -z "$param_key" ]] \
    && {
      echo "Usage: yaml_get_server_param <yaml_file> <server_type> <param_key>" >&2
      return 1
    }

  # Validate param_key to be one of the expected scalar values
  case "$param_key" in
    "vendor" | "num_numa_nodes" | "physical_cores" | "description" | "instance_slices") ;;
    *)
      echo "Error: Invalid param_key '$param_key'. Must be vendor, num_numa_nodes, physical_cores, description, or instance_slices." >&2
      return 1
      ;;
  esac

  local result
  if [[ "$param_key" == "instance_slices" ]]; then
    # Output the array as a multi-line string.
    result=$(yq ".server_types.\"${server_type}\".${param_key}[]" "$yaml_file" 2> /dev/null)
  else
    result=$(yq ".server_types.\"${server_type}\".${param_key}" "$yaml_file" 2> /dev/null)
  fi

  if [[ $? -ne 0 || "$result" == "null" ]]; then
    echo "Error: Could not retrieve '$param_key' for server '$server_type'." >&2
    return 1
  fi
  echo "$result"
  return 0
}

# Function to determine the server's type based on the CPU.
# Usage: yaml_get_server_type <yaml_file>
yaml_get_server_type() {
  local yaml_file="$1"
  yaml_file_check "$yaml_file" || return 1
  [[ -z "$yaml_file" ]] && {
    echo "Usage: yaml_get_server_type <yaml_file>" >&2
    return 1
  }

  # 1. Get Actual System Vendor
  local actual_vendor_id
  actual_vendor_id=$(lscpu | grep "Vendor ID:" | awk '{print $3}')
  local actual_vendor
  if [[ "$actual_vendor_id" == "GenuineIntel" ]]; then
    actual_vendor="Intel"
  elif [[ "$actual_vendor_id" == "AuthenticAMD" ]]; then
    actual_vendor="AMD"
  else
    actual_vendor="Unknown"
  fi

  # 2. Get Actual Physical Cores
  local actual_physical_cores
  actual_physical_cores=$(lscpu -p=CORE,SOCKET | grep -v '^#' | cut -d, -f1-2 | sort -u | wc -l)

  # 3. Get Actual NUMA Nodes
  local actual_num_numa_nodes
  actual_num_numa_nodes=$(lscpu -p=NODE | grep -v '^#' | sort -u | wc -l)

  # 4. Get Actual CPU Model Name (used for optional model_pattern
  # disambiguation, mirroring src/system/system.cpp:get_server_type()).
  local actual_model_name
  actual_model_name=$(lscpu | grep -m1 '^Model name:' \
    | sed 's/^Model name:[[:space:]]*//')

  local known_server_types
  mapfile -t known_server_types < <(yaml_get_server_types "$yaml_file")
  if [[ $? -ne 0 || ${#known_server_types[@]} -eq 0 ]]; then
    echo "Error: Could not retrieve server types from '$yaml_file' or list is empty." >&2
    return 1
  fi

  for known_server_type in "${known_server_types[@]}"; do
    # Skip empty lines if any from yaml_get_server_types output
    [[ -z "$known_server_type" ]] && continue

    local expected_vendor
    expected_vendor=$(yaml_get_server_param "$yaml_file" "$known_server_type" "vendor")
    [[ $? -ne 0 ]] && continue

    local expected_physical_cores
    expected_physical_cores=$(yaml_get_server_param "$yaml_file" "$known_server_type" "physical_cores")
    [[ $? -ne 0 ]] && continue

    local expected_num_numa_nodes
    expected_num_numa_nodes=$(yaml_get_server_param "$yaml_file" "$known_server_type" "num_numa_nodes")
    [[ $? -ne 0 ]] && continue
    #echo "Checking $known_server_type"
    #echo "Expected details - Vendor: $expected_vendor, Physical Cores: $expected_physical_cores, NUMA Nodes: $expected_num_numa_nodes" >&2
    #echo "Actual details   - Vendor: $actual_vendor, Physical Cores: $actual_physical_cores, NUMA Nodes: $actual_num_numa_nodes" >&2

    if [[ "$actual_vendor" == "$expected_vendor" &&
      "$actual_physical_cores" -eq "$expected_physical_cores" &&
      "$actual_num_numa_nodes" -eq "$expected_num_numa_nodes" ]]; then
      # Optional disambiguation by CPU model substring. Server types without
      # a model_pattern (or with an empty/null one) match any model name
      # that already passed the vendor/cores/numa check.
      local pattern_query=".server_types.\"${known_server_type}\".model_pattern // \"\""
      local expected_model_pattern
      expected_model_pattern=$(yq "$pattern_query" "$yaml_file" 2> /dev/null)
      if [[ -n "$expected_model_pattern" &&
        "$actual_model_name" != *"$expected_model_pattern"* ]]; then
        continue
      fi
      echo "$known_server_type"
      return 0
    fi
  done

  echo "Error: Could not determine a matching server type for the current system based on '$yaml_file'." >&2
  echo "System details - Vendor: $actual_vendor, Physical Cores: $actual_physical_cores, NUMA Nodes: $actual_num_numa_nodes" >&2
  return 1
}

# Function to get the list of slice indices for a given instance configuration.
# Usage: yaml_get_slices <yaml_file> <instance_id> <num_total_instances>
#   <instance_id> is the 0-indexed ID of the current instance.
#   <num_total_instances> is the total number of instances being configured.
yaml_get_slices() {
  local yaml_file="$1"
  local instance_id_str="$2"
  local num_total_instances_str="$3"

  yaml_file_check "$yaml_file" || return 1
  # Validate arguments
  [[ -z "$yaml_file" || -z "$instance_id_str" || -z "$num_total_instances_str" ]] \
    && {
      echo "Usage: yaml_get_slices <yaml_file> <instance_id> <num_total_instances>" >&2
      return 1
    }
  if ! [[ "$instance_id_str" =~ ^[0-9]+$ ]]; then
    echo "Error: instance_id '$instance_id_str' must be a non-negative integer." >&2
    return 1
  fi
  if ! [[ "$num_total_instances_str" =~ ^[1-9][0-9]*$ ]]; then
    echo "Error: num_total_instances '$num_total_instances_str' must be a positive integer." >&2
    return 1
  fi

  local instance_id=$((instance_id_str))
  local num_total_instances=$((num_total_instances_str))

  # 1. Determine current server type
  local current_server_type
  current_server_type=$(yaml_get_server_type "$yaml_file")
  if [[ $? -ne 0 || -z "$current_server_type" ]]; then
    echo "Error: Could not determine server type from '$yaml_file'. Cannot get slices." >&2
    return 1
  fi

  # 2. Fetch instance_slices array for this server type
  local instance_slices_yaml_output
  instance_slices_yaml_output=$(yq ".server_types.\"${current_server_type}\".instance_slices" "$yaml_file" 2> /dev/null)
  if [[ $? -ne 0 || -z "$instance_slices_yaml_output" || "$instance_slices_yaml_output" == "null" ]]; then
    echo "Error: Could not read 'instance_slices' for server type '$current_server_type' from '$yaml_file'." >&2
    return 1
  fi

  local instance_slices_bash_array
  # Convert yq output (e.g., "- 8\n- 4\n- 0\n...") to a bash array
  # First, use yq to output each element on a new line if it's not already
  mapfile -t instance_slices_bash_array < <(echo "$instance_slices_yaml_output" | yq '.[]' 2> /dev/null)
  if [[ $? -ne 0 && ${#instance_slices_bash_array[@]} -eq 0 ]]; then
    # If mapfile is empty, it means yq .[] did not produce output, or yq itself errored.
    echo "Error: Failed to parse 'instance_slices' array for server type '$current_server_type'." >&2
    return 1
  fi

  # 3. Determine slices_per_this_config
  local num_entries_in_instance_slices=${#instance_slices_bash_array[@]}
  if [[ "$num_total_instances" -gt "$num_entries_in_instance_slices" ]]; then
    echo "Error: num_total_instances ($num_total_instances) exceeds the number of entries (${num_entries_in_instance_slices}) in 'instance_slices' for server type '$current_server_type'." >&2
    return 1
  fi

  if [[ "$instance_id" -ge "$num_total_instances" ]]; then
    echo "Error: instance_id ($instance_id) must be less than num_total_instances ($num_total_instances)." >&2
    return 1
  fi

  local array_idx=$((num_total_instances - 1))
  local slices_per_this_config=${instance_slices_bash_array[$array_idx]}

  if [[ -z "$slices_per_this_config" || "$slices_per_this_config" -eq 0 ]]; then
    echo "Error: Configuration of $num_total_instances instances is not supported for server type '$current_server_type' (slices per instance is $slices_per_this_config)." >&2
    return 1
  fi

  # 4. Calculate and output slice indices
  local start_slice_index=$((instance_id * slices_per_this_config))
  for ((i = 0; i < slices_per_this_config; i++)); do
    echo $((start_slice_index + i))
  done

  return 0
}

# Helper function to calculate peer hardware threads for core specifications
# Usage: calculate_peer_hts <core_spec> <physical_cores>
calculate_peer_hts() {
  local core_spec="$1"
  local physical_cores="$2"

  # Extract all unique numbers, calculate peers, then substitute back
  local numbers=$(echo "$core_spec" | grep -oE '[0-9]+' | sort -nu)
  local result="$core_spec"

  for num in $numbers; do
    local peer=$((num < physical_cores ? num + physical_cores : num - physical_cores))
    result="${result//$num/$peer}"
  done

  echo "$result"
}

# Function to get a comma-delimited string of specified resource items for a given instance configuration.
# Usage: yaml_get_resource [--peer] <yaml_file> <instance_id> <num_total_instances> <resource_key>
# resource_key can be: devices, rinzler_cores, tron_cores, dev_cores, or numa_nodes
# --peer option: returns the peer hardware threads for core-based resources (tron_cores, rinzler_cores, dev_cores)
yaml_get_resource() {
  local return_peers=false
  # Parse and strip options
  local args=()
  for arg in "$@"; do
    if [[ "$arg" == "--peer" ]]; then
      return_peers=true
    else
      args+=("$arg")
    fi
  done
  local yaml_file="${args[0]}"
  local instance_id_str="${args[1]}"
  local num_total_instances_str="${args[2]}"
  local resource_key_arg="${args[3]}"
  # Validate arguments
  [[ -z "$yaml_file" || -z "$instance_id_str" || -z "$num_total_instances_str" || -z "$resource_key_arg" ]] \
    && {
      echo "Usage: yaml_get_resource [--peer] <yaml_file> <instance_id> <num_total_instances> <resource_key>" >&2
      return 1
    }
  [[ ! -f "$yaml_file" ]] && {
    echo "Error: YAML file '$yaml_file' not found." >&2
    return 1
  }
  if ! [[ "$instance_id_str" =~ ^[0-9]+$ && "$num_total_instances_str" =~ ^[1-9][0-9]*$ ]]; then
    echo "Error: instance_id must be a non-negative integer and num_total_instances must be a positive integer." >&2
    return 1
  fi

  local instance_id=$((instance_id_str))
  local num_total_instances=$((num_total_instances_str))

  # 1. Determine current server type
  local current_server_type
  current_server_type=$(yaml_get_server_type "$yaml_file")
  if [[ $? -ne 0 || -z "$current_server_type" ]]; then
    echo "Error: Could not determine server type from '$yaml_file'. Cannot get resource '$resource_key_arg'." >&2
    return 1
  fi

  # 2. Use resource_key_arg directly as the YAML key
  local yaml_key_to_query="$resource_key_arg"

  local collected_items=()

  # 4. Get slice indices for this instance configuration (for other resource keys)
  local slice_indices
  mapfile -t slice_indices < <(yaml_get_slices "$yaml_file" "$instance_id" "$num_total_instances")
  if [[ $? -ne 0 || ${#slice_indices[@]} -eq 0 ]]; then
    echo "Error: Could not get slice indices for instance $instance_id of $num_total_instances. (Server '$current_server_type', Resource '$yaml_key_to_query')" >&2
    return 1
  fi

  # 5. Collect resource items for these slices
  for slice_idx in "${slice_indices[@]}"; do
    if ! [[ "$slice_idx" =~ ^[0-9]+$ ]]; then # Should be guaranteed by yaml_get_slices
      echo "Warning: Invalid slice index '$slice_idx' obtained for resource '$yaml_key_to_query'. Skipping." >&2
      continue
    fi

    local item
    item=$(yq ".server_types.\"${current_server_type}\".${yaml_key_to_query}[${slice_idx}]" "$yaml_file" 2> /dev/null)

    if [[ $? -eq 0 && "$item" != "null" && -n "$item" ]]; then
      collected_items+=("$item")
    else
      echo "Warning: No '$yaml_key_to_query' found or error for server '$current_server_type', slice index '$slice_idx' in '$yaml_file'." >&2
    fi
  done

  # 6. Output results, calculating peer HTs if requested
  if [[ "$return_peers" == true && "$resource_key_arg" == *"core"* ]]; then
    local physical_cores
    physical_cores=$(yaml_get_server_param "$yaml_file" "$current_server_type" "physical_cores")
    [[ $? -ne 0 ]] && {
      echo "Error: Could not get physical_cores for '$current_server_type'." >&2
      return 1
    }

    local peer_results=()
    for item in "${collected_items[@]}"; do
      peer_results+=($(calculate_peer_hts "$item" "$physical_cores"))
    done
    collected_items=("${peer_results[@]}")
  fi
  local IFS=',',
  echo "${collected_items[*]}"
  return 0
}

# Function to get a comma-delimited string of platform core definitions.
# Usage: yaml_get_platform_cores <yaml_file>
yaml_get_platform_cores() {
  local yaml_file="$1"
  yaml_file_check "$yaml_file" || return 1
  [[ -z "$yaml_file" ]] && {
    echo "Usage: yaml_get_platform_cores <yaml_file>" >&2
    return 1
  }

  local current_server_type
  current_server_type=$(yaml_get_server_type "$yaml_file")
  [[ $? -ne 0 || -z "$current_server_type" ]] && return 1

  local platform_core_items_yaml
  platform_core_items_yaml=$(yq ".server_types.\"${current_server_type}\".platform_cores" "$yaml_file" 2> /dev/null)

  if [[ $? -eq 1 || -z "$platform_core_items_yaml" || "$platform_core_items_yaml" == "null" ]]; then
    echo "Warning: Could not retrieve or empty 'platform_cores' for server type '$current_server_type' from '$yaml_file'." >&2
    return 1
  fi

  echo "$platform_core_items_yaml"
  return 0
}

count_ranges() {
  local ranges="$1"
  declare -A unique_numbers
  IFS=',' read -ra range_array <<< "$ranges"
  for item in "${range_array[@]}"; do
    if [[ "$item" == *-* ]]; then
      local start="${item%-*}"
      local end="${item#*-}"
      for ((i = start; i <= end; i++)); do
        unique_numbers[$i]=1
      done
    else
      unique_numbers[$item]=1
    fi
  done
  #echo "Total unique numbers in ranges $ranges: ${#unique_numbers[@]}"
  echo "${#unique_numbers[@]}"
}

test_count_ranges() {
  # count_ranges "1-4,6,10-12" -->  1-4,6,10-12: 8" (1,2,3,4,6,10,11,12)
  if [ $(count_ranges "1-4,6,10-12") -ne 8 ]; then
    echo "Error: count_ranges '1-4,6,10-12' should be 8"
    return 1
  fi

  # count_ranges "1-3,2,5" --> 1-3,2,5: 4" (1,2,3,5 - no duplicate 2)
  if [ $(count_ranges "1-3,2,5") -ne 4 ]; then
    echo "Error: count_ranges '1-3,2,5' should be 4"
    return 1
  fi

  # count_ranges "5,7,5,9" --> 5,7,5,9: 3" (5,7,9 - no duplicate 5)
  if [ $(count_ranges "5,7,5,9") -ne 3 ]; then
    echo "Error: count_ranges '5,7,5,9' should be 3"
    return 1
  fi
  echo "Success: count_ranges tests passed"
  return 0
}

omp_place_ranges() {
  local ranges="$1"
  declare -A unique_numbers
  local result=""
  IFS=',' read -ra range_array <<< "$ranges"

  # Collect unique numbers
  for item in "${range_array[@]}"; do
    if [[ "$item" == *-* ]]; then
      local start="${item%-*}"
      local end="${item#*-}"
      for ((i = start; i <= end; i++)); do
        unique_numbers[$i]=1
      done
    else
      unique_numbers[$item]=1
    fi
  done
  # Print as comma-separated {num} format
  for num in $(printf '%s\n' "${!unique_numbers[@]}" | sort -n); do
    [[ -n "$result" ]] && result="$result,"
    result="$result{$num}"
  done

  echo "$result"
}

test_omp_place_ranges() {
  # omp_place_ranges "1-4,6,10-12" -->  {1},{2},{3},{4},{6},{10},{11},{12}
  if [ $(omp_place_ranges "1-4,6,10-12") != "{1},{2},{3},{4},{6},{10},{11},{12}" ]; then
    echo "Error: omp_place_ranges '1-4,6,10-12' should be '{1},{2},{3},{4},{6},{10},{11},{12}'"
    return 1
  fi

  # omp_place_ranges "1-3,2,5" --> 1-3,2,5: 4" (1,2,3,5 - no duplicate 2)
  if [ $(omp_place_ranges "1-3,2,5") != "{1},{2},{3},{5}" ]; then
    echo "Error: omp_place_ranges '1-3,2,5' should be '{1},{2},{3},{5}'"
    return 1
  fi

  # omp_place_ranges "5,7,5,9" --> 5,7,5,9: 3" (5,7,9 - no duplicate 5)
  if [ $(omp_place_ranges "5,7,5,9") != "{5},{7},{9}" ]; then
    echo "Error: omp_place_ranges '5,7,5,9' should be '{5},{7},{9}'"
    return 1
  fi
  echo "Success: omp_place_ranges tests passed"
  return 0
}
