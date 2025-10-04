"""
Pipeline执行器 - 解析pipeline定义并高效执行
支持依赖关系、并行执行、数据传递、结果保存（文本、图片）
"""
import asyncio
import logging
import re
from typing import Dict, Any, List, Set, Optional
from collections import defaultdict, deque
from pathlib import Path
from datetime import datetime
import json
import base64

from rate_limiter import RateLimiter
from api_client import create_api_client

logger = logging.getLogger(__name__)


class PipelineExecutor:
    """Pipeline执行引擎"""
    
    def __init__(
        self,
        pipeline_config: Dict[str, Any],
        model_configs: Dict[str, Any],
        limiters: Dict[str, RateLimiter],
        retry_config: Dict[str, Any]
    ):
        self.pipeline_config = pipeline_config
        self.model_configs = model_configs
        self.limiters = limiters
        self.retry_config = retry_config
        
        # 初始化API客户端
        self.api_clients = {}
        for model_name, model_config in model_configs.items():
            config_with_name = {**model_config, "name": model_name}
            self.api_clients[model_name] = create_api_client(config_with_name, retry_config)
        
        # 存储步骤的输出结果
        self.step_outputs: Dict[str, Any] = {}
        
        # 全局参数
        self.params = pipeline_config.get("params", {})
        
        # 输出目录配置
        self.output_dir = pipeline_config.get("output_dir", "outputs")
        Path(self.output_dir).mkdir(parents=True, exist_ok=True)
        
        logger.info(f"初始化Pipeline: {pipeline_config.get('name', 'unnamed')}")
        logger.info(f"输出目录: {self.output_dir}")
    
    async def run(self, batch_size: int = 1):
        """
        执行整个pipeline
        
        Args:
            batch_size: 批量执行的数量（例如生成10组漫画）
        """
        steps = self.pipeline_config.get("steps", [])
        
        # 构建依赖图
        dependency_graph = self._build_dependency_graph(steps)
        
        # 拓扑排序获取执行顺序
        execution_order = self._topological_sort(dependency_graph, steps)
        
        logger.info(f"执行顺序: {execution_order}")
        
        # 批量执行
        num_groups = self.params.get("num_groups", batch_size)
        
        tasks = []
        for group_id in range(num_groups):
            task = self._execute_pipeline_instance(
                steps, execution_order, dependency_graph, group_id
            )
            tasks.append(task)
        
        # 并发执行所有批次
        results = await asyncio.gather(*tasks, return_exceptions=True)
        
        # 统计结果
        successful = sum(1 for r in results if not isinstance(r, Exception))
        failed = len(results) - successful
        
        logger.info(f"Pipeline执行完成: 成功={successful}, 失败={failed}")
        
        return results
    
    async def _execute_pipeline_instance(
        self,
        steps: List[Dict],
        execution_order: List[str],
        dependency_graph: Dict[str, Set[str]],
        group_id: int
    ) -> Dict[str, Any]:
        """执行单个pipeline实例（例如生成一组漫画）"""
        
        instance_outputs = {}
        
        logger.info(f"开始执行 Group {group_id}")
        
        for step_id in execution_order:
            step = next(s for s in steps if s["id"] == step_id)
            
            # 等待依赖步骤完成
            depends_on = step.get("depends_on", [])
            # （在当前实现中，拓扑排序已保证顺序）
            
            # 检查是否需要并行执行
            parallel_for = step.get("parallel_for")
            
            if parallel_for:
                # 并行执行多个任务
                result = await self._execute_parallel_step(
                    step, instance_outputs, group_id
                )
            else:
                # 执行单个任务
                result = await self._execute_step(
                    step, instance_outputs, group_id
                )
            
            instance_outputs[step_id] = result
            logger.info(f"Group {group_id} - 步骤 {step_id} 完成")
            
            # 检查是否需要保存结果
            if "save" in step:
                await self._save_step_output(step, result, group_id)
        
        logger.info(f"Group {group_id} 执行完成")
        return instance_outputs
    
    async def _execute_step(
        self,
        step: Dict[str, Any],
        instance_outputs: Dict[str, Any],
        group_id: int
    ) -> Any:
        """执行单个步骤"""
        
        step_id = step["id"]
        model_name = step["model"]
        prompt_template = step["prompt"]
        
        # 准备输入数据
        inputs = self._prepare_inputs(step, instance_outputs)
        
        # 渲染prompt
        prompt = self._render_prompt(prompt_template, inputs)
        
        # 准备图片输入（如果有）
        image_input = self._prepare_image_input(step, inputs)
        
        # 获取API客户端和限流器
        client = self.api_clients[model_name]
        limiter = self.limiters[model_name]
        
        # 估算token
        estimated_tokens = client.estimate_tokens(prompt)
        
        # 等待速率限制许可
        await limiter.acquire(estimated_tokens)
        
        # 调用API
        logger.info(f"Group {group_id} - 执行步骤: {step_id}")
        if image_input:
            logger.debug(f"携带图片输入: {image_input.get('mime_type')}, {len(image_input.get('data', b''))} bytes")
        response = await client.call(prompt, image=image_input)
        
        # 提取输出
        outputs = self._extract_outputs(step, response)
        
        return outputs
    
    async def _execute_parallel_step(
        self,
        step: Dict[str, Any],
        instance_outputs: Dict[str, Any],
        group_id: int
    ) -> List[Any]:
        """并行执行步骤（例如并行生成每个格子）"""
        
        parallel_for = step["parallel_for"]
        
        # 获取要并行处理的数据列表
        data_list = self._resolve_reference(parallel_for, instance_outputs)
        
        if not isinstance(data_list, list):
            raise ValueError(f"parallel_for 必须引用一个列表: {parallel_for}")
        
        logger.info(f"Group {group_id} - 并行执行 {len(data_list)} 个子任务")
        
        # 创建并行任务
        tasks = []
        for idx, data_item in enumerate(data_list):
            task = self._execute_parallel_item(
                step, instance_outputs, data_item, idx, group_id
            )
            tasks.append(task)
        
        # 并发执行
        results = await asyncio.gather(*tasks)
        
        return results
    
    async def _execute_parallel_item(
        self,
        step: Dict[str, Any],
        instance_outputs: Dict[str, Any],
        data_item: Any,
        item_index: int,
        group_id: int
    ) -> Any:
        """执行并行步骤中的单个项"""
        
        step_id = step["id"]
        model_name = step["model"]
        prompt_template = step["prompt"]
        
        # 准备输入数据（包括当前项）
        inputs = self._prepare_inputs(step, instance_outputs)
        inputs["item"] = data_item
        inputs["index"] = item_index
        
        # 渲染prompt
        prompt = self._render_prompt(prompt_template, inputs)
        
        # 准备图片输入（如果有）
        image_input = self._prepare_image_input(step, inputs)
        
        # 获取API客户端和限流器
        client = self.api_clients[model_name]
        limiter = self.limiters[model_name]
        
        # 估算token
        estimated_tokens = client.estimate_tokens(prompt)
        
        # 等待速率限制许可
        await limiter.acquire(estimated_tokens)
        
        # 调用API
        logger.info(f"Group {group_id} - {step_id}[{item_index}] 执行中")
        if image_input:
            logger.debug(f"携带图片输入: {image_input.get('mime_type')}, {len(image_input.get('data', b''))} bytes")
        response = await client.call(prompt, image=image_input)
        
        # 提取输出
        outputs = self._extract_outputs(step, response)
        
        return outputs
    
    def _prepare_inputs(
        self,
        step: Dict[str, Any],
        instance_outputs: Dict[str, Any]
    ) -> Dict[str, Any]:
        """准备步骤的输入数据"""
        
        inputs = {}
        
        # 静态输入
        if "inputs" in step:
            inputs.update(step["inputs"])
        
        # 从其他步骤获取输入
        if "inputs_from" in step:
            for input_name, reference in step["inputs_from"].items():
                value = self._resolve_reference(reference, instance_outputs)
                inputs[input_name] = value
        
        # 添加全局参数
        inputs.update(self.params)
        
        return inputs
    
    def _prepare_image_input(
        self,
        step: Dict[str, Any],
        inputs: Dict[str, Any]
    ) -> Optional[Dict[str, Any]]:
        """
        准备图片输入数据
        
        支持两种方式：
        1. 从配置中指定图片字段：image_input: "field_name"
        2. 从文件路径读取：image_path: "/path/to/image.png"
        
        Returns:
            图片数据字典，格式：{"data": bytes, "mime_type": str}
            如果没有图片输入，返回 None
        """
        # 方式1：从 inputs 中获取图片字段
        image_field = step.get("image_input")
        if image_field and image_field in inputs:
            image_data = inputs[image_field]
            
            # 如果已经是正确格式
            if isinstance(image_data, dict) and "data" in image_data and "mime_type" in image_data:
                return image_data
            
            # 如果是 bytes，尝试推断 MIME 类型
            if isinstance(image_data, bytes):
                mime_type = self._detect_image_mime_type(image_data)
                return {
                    "data": image_data,
                    "mime_type": mime_type
                }
        
        # 方式2：从文件路径读取
        image_path = step.get("image_path")
        if image_path:
            try:
                # 渲染路径中的变量
                image_path = self._render_prompt(image_path, inputs)
                
                # 读取图片文件
                with open(image_path, "rb") as f:
                    image_data = f.read()
                
                # 根据文件扩展名确定 MIME 类型
                mime_type = self._get_mime_type_from_path(image_path)
                
                return {
                    "data": image_data,
                    "mime_type": mime_type
                }
            except Exception as e:
                logger.error(f"读取图片文件失败 {image_path}: {e}")
                return None
        
        return None
    
    def _detect_image_mime_type(self, data: bytes) -> str:
        """根据文件头检测图片 MIME 类型"""
        # 检查常见的图片格式文件头
        if data.startswith(b'\x89PNG\r\n\x1a\n'):
            return "image/png"
        elif data.startswith(b'\xff\xd8\xff'):
            return "image/jpeg"
        elif data.startswith(b'GIF87a') or data.startswith(b'GIF89a'):
            return "image/gif"
        elif data.startswith(b'RIFF') and b'WEBP' in data[:12]:
            return "image/webp"
        else:
            # 默认为 PNG
            return "image/png"
    
    def _get_mime_type_from_path(self, path: str) -> str:
        """根据文件路径获取 MIME 类型"""
        path_lower = path.lower()
        if path_lower.endswith('.png'):
            return "image/png"
        elif path_lower.endswith(('.jpg', '.jpeg')):
            return "image/jpeg"
        elif path_lower.endswith('.gif'):
            return "image/gif"
        elif path_lower.endswith('.webp'):
            return "image/webp"
        else:
            return "image/png"  # 默认
    
    def _resolve_reference(self, reference: str, instance_outputs: Dict[str, Any]) -> Any:
        """
        解析引用，例如：
        - "generate_script.style" -> instance_outputs["generate_script"]["style"]
        - "generate_script.frames[*]" -> instance_outputs["generate_script"]["frames"]
        """
        parts = reference.split(".")
        
        current = instance_outputs
        for part in parts:
            if "[*]" in part:
                part = part.replace("[*]", "")
            
            if isinstance(current, dict):
                current = current.get(part)
            else:
                raise ValueError(f"无法解析引用: {reference}")
        
        return current
    
    def _render_prompt(self, template: str, inputs: Dict[str, Any]) -> str:
        """渲染prompt模板"""
        
        result = template
        
        # 替换 {variable} 格式的变量
        for key, value in inputs.items():
            placeholder = "{" + key + "}"
            if placeholder in result:
                # 如果值是复杂对象，转为JSON
                if isinstance(value, (dict, list)):
                    value_str = json.dumps(value, ensure_ascii=False, indent=2)
                else:
                    value_str = str(value)
                
                result = result.replace(placeholder, value_str)
        
        return result
    
    def _extract_outputs(self, step: Dict[str, Any], response: Dict[str, Any]) -> Dict[str, Any]:
        """从API响应中提取输出"""
        
        outputs_config = step.get("outputs", {})
        
        if not outputs_config:
            # 如果没有定义outputs，返回整个响应
            return response
        
        extracted = {}
        
        for output_name, json_path in outputs_config.items():
            # 简化的JSONPath解析（只支持 $.field 格式）
            if json_path.startswith("$."):
                field = json_path[2:]
                
                # 如果指定字段在 response 中存在，直接使用
                if field in response:
                    extracted[output_name] = response[field]
                else:
                    # 字段不存在，尝试从 content 中提取
                    content = response.get("content", "")
                    
                    # 尝试解析 content 为 JSON
                    parsed_content = self._try_parse_json_from_content(content)
                    
                    if parsed_content and field in parsed_content:
                        # 从解析的 JSON 中提取字段
                        extracted[output_name] = parsed_content[field]
                    elif field == "content":
                        # 如果就是要获取 content 字段本身
                        extracted[output_name] = content
                    else:
                        # 实在找不到，返回 content
                        extracted[output_name] = content
            else:
                extracted[output_name] = response
        
        return extracted
    
    def _try_parse_json_from_content(self, content: str) -> Optional[Dict]:
        """
        尝试从 content 字符串中提取并解析 JSON
        支持从 Markdown 代码块中提取 JSON
        """
        if not content or not isinstance(content, str):
            return None
        
        try:
            # 尝试直接解析
            return json.loads(content)
        except:
            pass
        
        try:
            # 尝试从 ```json 代码块中提取
            import re
            # 匹配 ```json ... ``` 或 ``` ... ```
            json_pattern = r'```(?:json)?\s*\n(.*?)\n```'
            matches = re.findall(json_pattern, content, re.DOTALL)
            if matches:
                # 尝试解析第一个匹配的代码块
                return json.loads(matches[0])
        except:
            pass
        
        return None
    
    def _build_dependency_graph(self, steps: List[Dict]) -> Dict[str, Set[str]]:
        """构建依赖关系图"""
        
        graph = defaultdict(set)
        
        for step in steps:
            step_id = step["id"]
            depends_on = step.get("depends_on", [])
            
            for dep in depends_on:
                graph[step_id].add(dep)
        
        return dict(graph)
    
    def _topological_sort(
        self,
        dependency_graph: Dict[str, Set[str]],
        steps: List[Dict]
    ) -> List[str]:
        """拓扑排序获取执行顺序"""
        
        # 计算入度
        in_degree = defaultdict(int)
        all_steps = {step["id"] for step in steps}
        
        for step_id in all_steps:
            if step_id not in in_degree:
                in_degree[step_id] = 0
        
        for step_id, deps in dependency_graph.items():
            for dep in deps:
                in_degree[step_id] += 1
        
        # BFS拓扑排序
        queue = deque([sid for sid in all_steps if in_degree[sid] == 0])
        result = []
        
        while queue:
            current = queue.popleft()
            result.append(current)
            
            # 减少依赖此步骤的其他步骤的入度
            for step_id, deps in dependency_graph.items():
                if current in deps:
                    in_degree[step_id] -= 1
                    if in_degree[step_id] == 0:
                        queue.append(step_id)
        
        if len(result) != len(all_steps):
            raise ValueError("Pipeline存在循环依赖！")
        
        return result
    
    async def _save_step_output(
        self,
        step: Dict[str, Any],
        result: Any,
        group_id: int
    ):
        """
        保存步骤输出（支持文本和图片）
        
        save配置格式：
        save:
          enabled: true
          path: "articles/{step_id}_{group_id}.txt"  # 支持变量替换
          format: "txt"  # txt, json, markdown, image
          fields: ["article", "title"]  # 要保存的字段，不指定则保存全部
          image_field: "image_url"  # 图片字段名（当format=image时）
          image_format: "png"  # 图片格式：png, jpg, webp等
        """
        save_config = step.get("save", {})
        
        if not save_config.get("enabled", True):
            return
        
        step_id = step["id"]
        save_format = save_config.get("format", "json")
        
        # 特殊处理：图片保存
        if save_format == "image":
            await self._save_images(step, result, group_id, save_config)
            return
        
        fields = save_config.get("fields")
        
        # 构建文件路径
        path_template = save_config.get("path", f"{step_id}/{step_id}_{{group_id}}.{save_format}")
        file_path = path_template.format(
            step_id=step_id,
            group_id=group_id,
            timestamp=datetime.now().strftime("%Y%m%d_%H%M%S")
        )
        
        # 完整路径
        full_path = Path(self.output_dir) / file_path
        full_path.parent.mkdir(parents=True, exist_ok=True)
        
        # 准备要保存的数据
        if fields:
            # 只保存指定字段
            data_to_save = {}
            for field in fields:
                if isinstance(result, dict) and field in result:
                    data_to_save[field] = result[field]
                elif isinstance(result, list):
                    # 如果是列表结果（并行执行），提取每个元素的字段
                    data_to_save[field] = [
                        item.get(field) if isinstance(item, dict) else item
                        for item in result
                    ]
        else:
            # 保存全部
            data_to_save = result
        
        # 根据格式保存
        try:
            if save_format == "json":
                with open(full_path, "w", encoding="utf-8") as f:
                    json.dump(data_to_save, f, ensure_ascii=False, indent=2)
            
            elif save_format == "txt":
                with open(full_path, "w", encoding="utf-8") as f:
                    if isinstance(data_to_save, dict):
                        # 字典格式化输出
                        for key, value in data_to_save.items():
                            f.write(f"=== {key} ===\n")
                            f.write(str(value))
                            f.write("\n\n")
                    elif isinstance(data_to_save, list):
                        # 列表格式化输出
                        for i, item in enumerate(data_to_save):
                            f.write(f"=== Item {i+1} ===\n")
                            f.write(str(item))
                            f.write("\n\n")
                    else:
                        f.write(str(data_to_save))
            
            elif save_format == "markdown" or save_format == "md":
                with open(full_path, "w", encoding="utf-8") as f:
                    f.write(f"# {step_id} - Group {group_id}\n\n")
                    f.write(f"生成时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n\n")
                    
                    if isinstance(data_to_save, dict):
                        for key, value in data_to_save.items():
                            f.write(f"## {key}\n\n")
                            f.write(str(value))
                            f.write("\n\n")
                    else:
                        f.write(str(data_to_save))
            
            else:
                logger.warning(f"不支持的保存格式: {save_format}，使用JSON")
                with open(full_path, "w", encoding="utf-8") as f:
                    json.dump(data_to_save, f, ensure_ascii=False, indent=2)
            
            logger.info(f"已保存步骤 {step_id} (Group {group_id}) 的输出到: {full_path}")
            
        except Exception as e:
            logger.error(f"保存步骤输出失败: {e}")
    
    async def _save_images(
        self,
        step: Dict[str, Any],
        result: Any,
        group_id: int,
        save_config: Dict[str, Any]
    ):
        """
        保存API生成的图片
        
        支持两种图片数据格式：
        1. 二进制数据 (bytes) - 如 Gemini inline_data.data
        2. Base64 编码字符串 - 如 data:image/png;base64,... 或纯 base64
        """
        step_id = step["id"]
        image_field = save_config.get("image_field", "image")
        image_format = save_config.get("image_format", "png")
        
        # 提取图片数据
        images_to_save = []
        
        if isinstance(result, dict):
            # 单个结果
            if image_field in result:
                images_to_save.append((0, result[image_field]))
        elif isinstance(result, list):
            # 列表结果（并行执行）
            for idx, item in enumerate(result):
                if isinstance(item, dict) and image_field in item:
                    images_to_save.append((idx, item[image_field]))
        
        # 保存每个图片
        for idx, image_data in images_to_save:
            try:
                # 构建文件路径
                if len(images_to_save) > 1:
                    # 多张图片，使用索引
                    path_template = save_config.get(
                        "path", 
                        f"{step_id}/{step_id}_{{group_id}}_{{index}}.{image_format}"
                    )
                    file_path = path_template.format(
                        step_id=step_id,
                        group_id=group_id,
                        index=idx,
                        timestamp=datetime.now().strftime("%Y%m%d_%H%M%S")
                    )
                else:
                    # 单张图片
                    path_template = save_config.get(
                        "path",
                        f"{step_id}/{step_id}_{{group_id}}.{image_format}"
                    )
                    file_path = path_template.format(
                        step_id=step_id,
                        group_id=group_id,
                        timestamp=datetime.now().strftime("%Y%m%d_%H%M%S")
                    )
                
                full_path = Path(self.output_dir) / file_path
                full_path.parent.mkdir(parents=True, exist_ok=True)
                
                # 根据数据类型保存
                if isinstance(image_data, bytes):
                    # 二进制数据 (如 Gemini inline_data.data)
                    with open(full_path, "wb") as f:
                        f.write(image_data)
                    logger.debug(f"保存二进制图片数据")
                
                elif isinstance(image_data, str):
                    # Base64 编码的字符串
                    if image_data.startswith("data:image"):
                        # Data URL 格式: data:image/png;base64,xxx
                        await self._save_base64_image(image_data, full_path)
                        logger.debug(f"保存 Data URL 格式图片")
                    elif len(image_data) > 100:
                        # 可能是纯 base64 字符串
                        await self._save_base64_image(image_data, full_path)
                        logger.debug(f"保存纯 base64 图片")
                    else:
                        logger.warning(f"无法识别的图片数据格式: {image_data[:50]}...")
                        continue
                
                else:
                    logger.warning(f"不支持的图片数据类型: {type(image_data)}")
                    continue
                
                # 获取文件大小
                file_size = full_path.stat().st_size
                logger.info(f"已保存图片 {step_id} (Group {group_id}, Index {idx}) 到: {full_path} ({file_size:,} bytes)")
                
            except Exception as e:
                logger.error(f"保存图片失败 (Index {idx}): {e}")
                import traceback
                logger.debug(traceback.format_exc())
    
    async def _save_base64_image(self, data: str, save_path: Path):
        """保存base64编码的图片"""
        # 解析 data URL 格式: data:image/png;base64,iVBORw0KGgoAAAANS...
        if "base64," in data:
            base64_data = data.split("base64,", 1)[1]
        else:
            # 纯 base64 字符串
            base64_data = data
        
        # 解码并保存
        try:
            image_bytes = base64.b64decode(base64_data)
            with open(save_path, "wb") as f:
                f.write(image_bytes)
        except Exception as e:
            logger.error(f"Base64 解码失败: {e}")
            raise
    
    async def close(self):
        """关闭所有资源"""
        for client in self.api_clients.values():
            await client.close()

